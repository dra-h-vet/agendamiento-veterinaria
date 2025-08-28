import datetime
import os
import pytz
from flask import Flask, request, render_template_string, jsonify
from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build

app = Flask(__name__)

SCOPES = ['https://www.googleapis.com/auth/calendar']
CLIENT_SECRET_FILE = 'client_secret.json'
TOKEN_FILE = 'token.json'

def get_google_calendar_service():
    creds = None
    if os.path.exists(TOKEN_FILE):
        creds = Credentials.from_authorized_user_file(TOKEN_FILE, SCOPES)
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file(
                CLIENT_SECRET_FILE, SCOPES)
            creds = flow.run_local_server(port=0)
        with open(TOKEN_FILE, 'w') as token:
            token.write(creds.to_json())
    
    return build('calendar', 'v3', credentials=creds)

FORMULARIO_HTML = """
<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Agendamiento Veterinaria</title>
    <style>
        body {
            font-family: Arial, sans-serif;
            background-color: white;
            color: black;
            padding: 20px;
        }
        .container {
            max-width: 600px;
            margin: 0 auto;
            background-color: #fff;
            padding: 20px;
            border-radius: 8px;
            box-shadow: 0 0 10px rgba(0, 0, 0, 0.1);
        }
        .logo {
            text-align: center;
            margin-bottom: 20px;
        }
        .logo img {
            max-width: 300px;
        }
        h1, h2 {
            text-align: center;
            color: black;
        }
        form {
            display: grid;
            gap: 15px;
        }
        label {
            font-weight: bold;
        }
        input[type="text"], input[type="tel"], input[type="email"], input[type="date"], select, textarea {
            width: 100%;
            padding: 10px;
            border: 1px solid #ccc;
            border-radius: 4px;
            box-sizing: border-box;
            font-size: 16px;
        }
        input[type="submit"] {
            background-color: #8e44ad;
            color: white;
            border: none;
            padding: 15px 20px;
            font-size: 16px;
            border-radius: 4px;
            cursor: pointer;
            transition: background-color 0.3s ease;
        }
        input[type="submit"]:hover {
            background-color: #6a1b9a;
        }
    </style>
</head>
<body>
    <div class="container">
        <div class="logo">
            <img src="/static/logo_helena.png" alt="Logo Veterinaria Dra. H">
        </div>
        <h1>Agendamiento con Veterinaria Dra. H a Domicilio</h1>
        <p>Servicios con certificación Fear Free.</p>
        <form id="appointment-form" method="post" action="/schedule">
            <label for="nombre_tutor">Nombre del Tutor:</label><br>
            <input type="text" id="nombre_tutor" name="nombre_tutor" required><br>
            <label for="nombre_paciente">Nombre del Paciente:</label><br>
            <input type="text" id="nombre_paciente" name="nombre_paciente" required><br>
            <label for="email">Correo Electrónico:</label><br>
            <input type="email" id="email" name="email" required><br>
            <label for="contacto">Número de Contacto:</label><br>
            <input type="tel" id="contacto" name="contacto" required><br>
            <label for="direccion">Dirección:</label><br>
            <input type="text" id="direccion" name="direccion" placeholder="Ingresa la dirección" required><br>
            <label for="servicio">Servicio:</label><br>
            <select id="servicio" name="servicio">
                <option value="Consulta General">Consulta General</option>
                <option value="Toma de Exámenes">Toma de Exámenes</option>
                <option value="Vacunas">Vacunas</option>
                <option value="Desparacitación">Desparacitación</option>
                <option value="Microchip">Microchip</option>
                <option value="Etología">Etología</option>
                <option value="Otros">Otros</option>
            </select><br>
            <label for="observaciones">Observaciones de la Mascota:</label><br>
            <textarea id="observaciones" name="observaciones" rows="4" cols="50"></textarea><br>
            <label for="fecha">Fecha:</label><br>
            <input type="date" id="fecha" name="fecha" required><br>
            <label for="hora">Hora:</label><br>
            <select id="hora" name="hora" required></select><br>
            <input type="submit" value="Agendar Cita">
        </form>
    </div>
    <script>
        document.getElementById('fecha').addEventListener('change', function() {
            const fecha = this.value;
            if (fecha) {
                fetch(`/available_hours?date=${fecha}`)
                    .then(response => response.json())
                    .then(data => {
                        const horaSelect = document.getElementById('hora');
                        horaSelect.innerHTML = '';
                        if (data.length > 0) {
                            data.forEach(hora => {
                                const option = document.createElement('option');
                                option.value = hora;
                                option.text = hora;
                                horaSelect.appendChild(option);
                            });
                        } else {
                            const option = document.createElement('option');
                            option.text = 'No hay horas disponibles';
                            horaSelect.appendChild(option);
                        }
                    });
            }
        });

        function initAutocomplete() {
            const direccionInput = document.getElementById('direccion');
            const autocomplete = new google.maps.places.Autocomplete(direccionInput, {
                componentRestrictions: { 'country': ['cl'] },
                types: ['address'],
            });
        }
    </script>
    <script src="https://maps.googleapis.com/maps/api/js?key=AIzaSyDxT2Z9Yxlvi1-xWk-M_hvxnZFRrBTifEE&libraries=places&callback=initAutocomplete" async defer></script>
</body>
</html>
"""

@app.route('/')
def home():
    return render_template_string(FORMULARIO_HTML)

@app.route('/available_hours', methods=['GET'])
def available_hours():
    service = get_google_calendar_service()
    fecha_str = request.args.get('date')
    
    try:
        fecha = datetime.datetime.strptime(fecha_str, '%Y-%m-%d').date()
    except (ValueError, TypeError):
        return jsonify([])

    if fecha.weekday() >= 5:
        return jsonify([])

    tz = pytz.timezone('America/Santiago')
    available_slots_str = ["12:00", "13:30", "16:00", "17:30", "19:00"]
    available_slots = []

    for slot_time_str in available_slots_str:
        slot_hour, slot_minute = map(int, slot_time_str.split(':'))
        
        slot_start = tz.localize(datetime.datetime.combine(fecha, datetime.time(slot_hour, slot_minute)))
        slot_end = slot_start + datetime.timedelta(minutes=90)

        events_result = service.events().list(
            calendarId='primary',
            timeMin=slot_start.isoformat(),
            timeMax=slot_end.isoformat(),
            singleEvents=True
        ).execute()

        if not events_result.get('items'):
            available_slots.append(slot_time_str)

    return jsonify(available_slots)


@app.route('/schedule', methods=['POST'])
def schedule_appointment():
    nombre_tutor = request.form.get('nombre_tutor')
    nombre_paciente = request.form.get('nombre_paciente')
    email = request.form.get('email')
    contacto = request.form.get('contacto')
    direccion = request.form.get('direccion')
    servicio = request.form.get('servicio')
    observaciones = request.form.get('observaciones')
    fecha = request.form.get('fecha')
    hora = request.form.get('hora')

    start_time_str = f"{fecha}T{hora}:00"
    end_time_obj = datetime.datetime.fromisoformat(start_time_str) + datetime.timedelta(minutes=90)
    end_time_str = end_time_obj.isoformat()

    service = get_google_calendar_service()

    event = {
        'summary': f'{servicio} a Domicilio ({nombre_paciente})',
        'location': direccion,
        'description': (
            f'Cita agendada con la Dra. Helena\n'
            f'Servicio: {servicio}\n'
            f'Nombre del Tutor: {nombre_tutor}\n'
            f'Nombre del Paciente: {nombre_paciente}\n'
            f'Número de Contacto: {contacto}\n'
            f'Correo Electrónico: {email}\n'
            f'Observaciones: {observaciones}\n'
        ),
        'start': {
            'dateTime': start_time_str,
            'timeZone': 'America/Santiago',
        },
        'end': {
            'dateTime': end_time_str,
            'timeZone': 'America/Santiago',
        },
        'attendees': [
            {'email': email},
            {'email': 'dra.h.veterinaria@gmail.com'},
        ],
    }

    try:
        event = service.events().insert(calendarId='primary', body=event, sendUpdates='all').execute()
        return f'¡Cita agendada con éxito para {nombre_paciente} ({servicio})! Se ha enviado una notificación a los correos. Puedes verla en el calendario de Helena <a href="{event.get("htmlLink")}" target="_blank">aquí</a>.'
    except Exception as e:
        print(e)
        return f'Error al crear el evento: {e}'

if __name__ == '__main__':
    app.run()
