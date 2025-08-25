import azure.functions as func
import json
import logging
import os
import uuid
from datetime import datetime
from dataclasses import asdict
from models import FilePayload  # Asegúrate de que models.py esté en el mismo directorio o en el PYTHONPATH

from azure.eventgrid import EventGridPublisherClient, EventGridEvent
from azure.core.credentials import AzureKeyCredential

# Configuración por variables de entorno (más seguro que hardcodear)
TOPIC_ENDPOINT = os.environ["EVENTGRID_TOPIC_ENDPOINT"]  # p.ej. https://mitopic.westus2-1.eventgrid.azure.net/api/events
TOPIC_KEY = os.environ["EVENTGRID_TOPIC_KEY"]

client = EventGridPublisherClient(TOPIC_ENDPOINT, AzureKeyCredential(TOPIC_KEY))

app = func.FunctionApp(http_auth_level=func.AuthLevel.ANONYMOUS)


@app.function_name(name="func_orquestator")
@app.route(route=None, methods=["POST"])
def func_orquestator(req: func.HttpRequest) -> func.HttpResponse:
    try:
        # Lee el body como JSON
        data = req.get_json()

        # Mapea a tu modelo tipado
        payload = FilePayload(**data)

        # Logs estructurados y legibles en Azure
        logging.info(f"Archivo recibido: {payload.name}")
        logging.info(f"ID: {payload.id}")
        logging.info(f"Tipo: {payload.contentType}")
        logging.info(f"Última modificación: {payload.lastModified}")
        logging.info(f"Tamaño contenido (Base64): {len(payload.content)} caracteres")

        # Inferir documentType a partir del nombre
        lowered_name = payload.name.lower()
        if "admin" in lowered_name:
            doc_type = "admin"
        elif "bill" in lowered_name:
            doc_type = "billing"
        elif "contract" in lowered_name:
            doc_type = "contract"
        else:
            doc_type = "unknown"

        # Actualizar la instancia con documentType
        payload.documentType = doc_type

        # Crear evento para Event Grid
        event = EventGridEvent(
            subject=f"{doc_type}-{uuid.uuid4()}",
            event_type="DocumentClassified",
            data=asdict(payload),
            data_version="1.0",
            event_time=datetime.utcnow()
        )

        # Publicar evento
        client.send([event])
        logging.info(f"Evento publicado en Event Grid con subject={event.subject} y eventType={event.event_type}")

        # Respuesta HTTP
        return func.HttpResponse(
            json.dumps({"status": "ok", "fileName": payload.name}),
            status_code=200,
            mimetype="application/json"
        )

    except ValueError:
        logging.error("Error: El body no es JSON válido")
        return func.HttpResponse("Invalid JSON", status_code=400)

    except TypeError as e:
        logging.error(f"Error de mapeo al modelo: {e}")
        return func.HttpResponse("Invalid payload format", status_code=400)

    except Exception as e:
        logging.exception(f"Error inesperado: {e}")
        return func.HttpResponse("Internal Server Error", status_code=500)
