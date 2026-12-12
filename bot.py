import html
import os
import asyncio
from datetime import datetime, timezone, timedelta
from aiohttp import web
from dotenv import load_dotenv
from telegram import Update
from telegram.ext import ApplicationBuilder, CommandHandler, MessageHandler, filters, ContextTypes

from database import SessionLocal
from models import Transaccion
from ingestion import (
    procesar_mensaje_con_gemini,
    responder_consulta_financiera,
    procesar_captura_bancaria_con_gemini,
)

load_dotenv()

TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
PORT = int(os.environ.get("PORT", 10000))

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    saludo = (
        "👋 **¡Hola! Soy Clever, tu asesor financiero personal.**\n\n"
        "Puedes usarme de tres formas:\n"
        "1. **Registrar movimientos:** Escríbeme _'Gasté 20 soles en comida'_ o _'Me depositaron 50'_.\n"
        "2. **Enviar capturas bancarias:** Mándame una foto o captura de tu app (BCP, Yape, Plin, Interbank, BBVA) y registraré los movimientos automáticamente.\n"
        "3. **Hacer consultas:** Pregúntame _'¿En qué gasté más?'_, _'¿Cuánto he gastado?'_ o _'Dame un resumen'_."
    )
    await update.message.reply_text(saludo, parse_mode="Markdown")

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    texto_usuario = update.message.text
    if not texto_usuario:
        return
        
    await update.message.reply_chat_action("typing")
    
    try:
        analisis = procesar_mensaje_con_gemini(texto_usuario)
        
        if not analisis or "error" in analisis:
            err_msg = analisis.get("error", "Error desconocido") if isinstance(analisis, dict) else "Sin respuesta"
            await update.message.reply_text(f"❌ Error con Gemini: {err_msg}")
            return

        # CASO 1: EL USUARIO HACE UNA PREGUNTA / CONSULTA
        if analisis.get("intent") == "consulta":
            db = SessionLocal()
            try:
                registros = db.query(Transaccion).order_by(Transaccion.created_at.desc()).limit(50).all()
                lista_tx = [{
                    "fecha": r.created_at.strftime("%d/%m/%Y"),
                    "monto": float(r.amount),
                    "tipo": r.transaction_type,
                    "categoria": r.category,
                    "descripcion": r.description,
                    "medio": r.payment_method
                } for r in registros]
                
                respuesta_ia = responder_consulta_financiera(texto_usuario, lista_tx)
                await update.message.reply_text(respuesta_ia)
            finally:
                db.close()
            return

        # CASO 2: EL USUARIO REGISTRA UN GASTO O INGRESO
        if "amount" in analisis and analisis["amount"] > 0:
            db = SessionLocal()
            try:
                # 1. Calcular hora exacta de Perú (UTC-5)
                hora_peru = datetime.now(timezone.utc) - timedelta(hours=5)
                fecha_pe = hora_peru.strftime("%d/%m/%Y %I:%M %p")

                # 2. Guardar en created_at con la hora de Perú
                nueva = Transaccion(
                    amount=analisis["amount"],
                    currency=analisis.get("currency", "PEN"),
                    category=analisis.get("category", "Otros"),
                    transaction_type=analisis.get("transaction_type", "Gasto"),
                    payment_method=analisis.get("payment_method", "Efectivo"),
                    description=analisis.get("description", texto_usuario),
                    created_at=hora_peru  # <-- Corregido a created_at
                )
                db.add(nueva)
                db.commit()
                db.refresh(nueva)

                icono = "🔴" if nueva.transaction_type == "Gasto" else "🟢"
                respuesta = (
                    f"✅ **Transacción Registrada #{nueva.id}**\n\n"
                    f"📅 **Fecha:** {fecha_pe}\n"
                    f"📌 **Tipo:** {icono} {nueva.transaction_type}\n"
                    f"💰 **Monto:** S/. {nueva.amount:.2f} {nueva.currency}\n"
                    f"🏷️ **Categoría:** {nueva.category}\n"
                    f"💳 **Medio:** {nueva.payment_method}\n"
                    f"📝 **Descripción:** {nueva.description}"
                )
                await update.message.reply_text(respuesta, parse_mode="Markdown")
            finally:
                db.close()
        else:
            await update.message.reply_text("❌ No detecté un monto válido para registrar.")

    except Exception as e:
        await update.message.reply_text(f"❌ Error interno: {e}")

async def handle_photo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not update.message:
        return

    archivo_tg = None
    mime_type = "image/jpeg"

    if update.message.photo:
        archivo_tg = await update.message.photo[-1].get_file()
    elif update.message.document:
        archivo_tg = await update.message.document.get_file()
        mime_type = update.message.document.mime_type or "image/jpeg"

    if not archivo_tg:
        return

    await update.message.reply_chat_action("typing")

    try:
        image_bytes = bytes(await archivo_tg.download_as_bytearray())
        movimientos = await asyncio.to_thread(
            procesar_captura_bancaria_con_gemini,
            image_bytes,
            mime_type
        )

        if not movimientos:
            await update.message.reply_text(
                "No detecté movimientos financieros válidos en la imagen. Verifica que los montos y detalles sean visibles."
            )
            return

        registradas = []
        hora_peru = datetime.now(timezone.utc) - timedelta(hours=5)
        fecha_pe = hora_peru.strftime("%d/%m/%Y %I:%M %p")

        db = SessionLocal()
        try:
            for mov in movimientos:
                monto = float(mov.get("amount", 0) or 0)
                if monto <= 0:
                    continue
                nueva = Transaccion(
                    amount=monto,
                    currency=mov.get("currency", "PEN"),
                    category=mov.get("category", "Otros"),
                    transaction_type=mov.get("transaction_type", "Gasto"),
                    payment_method=mov.get("payment_method", "Transferencia bancaria"),
                    description=mov.get("description", "Movimiento bancario"),
                    created_at=hora_peru
                )
                db.add(nueva)
                registradas.append(nueva)

            if not registradas:
                await update.message.reply_text(
                    "No detecté movimientos financieros con monto válido en la imagen."
                )
                return

            db.commit()
            for tx in registradas:
                db.refresh(tx)
        except Exception:
            db.rollback()
            raise
        finally:
            db.close()

        if len(registradas) == 1:
            tx = registradas[0]
            icono = "🔴" if tx.transaction_type == "Gasto" else "🟢"
            respuesta = (
                f"✅ <b>Captura registrada #{tx.id}</b>\n\n"
                f"📅 <b>Fecha:</b> {html.escape(fecha_pe)}\n"
                f"📌 <b>Tipo:</b> {icono} {html.escape(tx.transaction_type)}\n"
                f"💰 <b>Monto:</b> S/ {tx.amount:,.2f} {html.escape(tx.currency)}\n"
                f"🏷️ <b>Categoría:</b> {html.escape(tx.category)}\n"
                f"💳 <b>Medio:</b> {html.escape(tx.payment_method)}\n"
                f"📝 <b>Descripción:</b> {html.escape(tx.description or '')}"
            )
        else:
            total_gastos = sum(t.amount for t in registradas if t.transaction_type == "Gasto")
            total_ingresos = sum(t.amount for t in registradas if t.transaction_type == "Ingreso")
            lineas = []
            for tx in registradas:
                icono = "🔴" if tx.transaction_type == "Gasto" else "🟢"
                simbolo = "S/" if tx.currency == "PEN" else tx.currency
                lineas.append(
                    f"• <b>#{tx.id}</b> {icono} {simbolo} {tx.amount:,.2f} — "
                    f"{html.escape(tx.description or '')} "
                    f"<i>({html.escape(tx.category)} · {html.escape(tx.payment_method)})</i>"
                )

            cuerpo = "\n".join(lineas)
            resumen_totales = []
            if total_ingresos > 0:
                resumen_totales.append(f"🟢 Ingresos: S/ {total_ingresos:,.2f}")
            if total_gastos > 0:
                resumen_totales.append(f"🔴 Gastos: S/ {total_gastos:,.2f}")

            respuesta = (
                f"✅ <b>{len(registradas)} movimientos registrados desde captura</b>\n"
                f"📅 <b>Fecha:</b> {html.escape(fecha_pe)}\n\n"
                f"{cuerpo}\n\n"
                f"{' | '.join(resumen_totales)}"
            )
            if len(respuesta) > 4000:
                respuesta = respuesta[:3980] + "\n..."

        await update.message.reply_text(respuesta, parse_mode="HTML")

    except Exception as e:
        await update.message.reply_text(f"❌ Error al procesar la captura: {e}")

async def handle_ping(request):
    return web.Response(text="Bot activo y saludable 🚀")

async def handle_webhook_correo(request):
    try:
        data = await request.json()
        texto_correo = data.get("mensaje", "")
        if texto_correo:
            analisis = procesar_mensaje_con_gemini(texto_correo)
            if analisis and analisis.get("amount", 0) > 0:
                db = SessionLocal()
                try:
                    nueva = Transaccion(
                        amount=analisis["amount"],
                        currency=analisis.get("currency", "PEN"),
                        category=analisis.get("category", "Otros"),
                        transaction_type=analisis.get("transaction_type", "Gasto"),
                        payment_method=analisis.get("payment_method", "Yape"),
                        description=analisis.get("description", "Notificación bancaria")
                    )
                    db.add(nueva)
                    db.commit()
                    return web.json_response({"status": "ok", "id": nueva.id})
                finally:
                    db.close()
        return web.json_response({"status": "ignorado"})
    except Exception as e:
        return web.json_response({"status": "error", "message": str(e)}, status=500)

async def main():
    if not TOKEN:
        print("❌ TELEGRAM_BOT_TOKEN no configurado.")
        return

    app = ApplicationBuilder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(MessageHandler(filters.PHOTO | filters.Document.IMAGE, handle_photo))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    
    await app.initialize()
    await app.start()
    await app.updater.start_polling(drop_pending_updates=True)
    print("Bot de Telegram iniciado...")

    server = web.Application()
    server.router.add_get("/", handle_ping)
    server.router.add_post("/webhook", handle_webhook_correo)
    
    runner = web.AppRunner(server)
    await runner.setup()
    site = web.TCPSite(runner, "0.0.0.0", PORT)
    await site.start()
    print(f"Servidor web escuchando en puerto {PORT}...")

    while True:
        await asyncio.sleep(3600)

if __name__ == "__main__":
    asyncio.run(main())