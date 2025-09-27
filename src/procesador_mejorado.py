import requests
import os
import time
import xml.etree.ElementTree as ET
from datetime import datetime

import csv
from concurrent.futures import ThreadPoolExecutor, as_completed

def main():
    # Lee el archivo de claves, consulta el SRI por cada una y guarda los resultados.
    # Al final muestra un resumen de lo procesado.
    print("=== 🔄 PROCESADOR SRI - ESTRUCTURA ACTUALIZADA ===")

    carpeta_input = "data/input"
    carpeta_emitidos = os.path.join(carpeta_input, "emitidos")
    carpeta_recibidos = os.path.join(carpeta_input, "recibidos")
    carpeta_salida = "data/output"
    carpeta_reportes = "reports"

    archivos_emitidos = [(os.path.join(carpeta_emitidos, f), "emitidos") for f in os.listdir(carpeta_emitidos) if f.endswith('.txt')]
    archivos_recibidos = [(os.path.join(carpeta_recibidos, f), "recibidos") for f in os.listdir(carpeta_recibidos) if f.endswith('.txt')]
    archivos_txt = archivos_emitidos + archivos_recibidos
    if not archivos_txt:
        print(f"❌ No se encontraron archivos TXT en {carpeta_emitidos} ni {carpeta_recibidos}")
        return

    tiempo_inicio = time.time()

    # Creo carpeta de reportes si no existe
    if not os.path.exists(carpeta_reportes):
        os.makedirs(carpeta_reportes)

    total_claves = 0
    total_con_comprobante = 0
    total_sin_comprobante = 0
    total_errores = 0

    def procesar_archivo(archivo_info):
        ruta_txt, tipo_archivo = archivo_info
        archivo_txt = os.path.basename(ruta_txt)
        print(f"\n=== Procesando archivo: {archivo_txt} ({tipo_archivo}) ===")
        fecha_hora = datetime.now().strftime("%Y%m%d_%H%M%S")
        archivo_reporte = os.path.join(carpeta_reportes, f"reporte_detallado_{tipo_archivo}_{archivo_txt.replace('.txt','')}_{fecha_hora}.csv")
        with open(ruta_txt, 'r', encoding='latin-1') as f:
            encabezados = f.readline().strip().split('\t')
            if 'CLAVE_ACCESO' not in encabezados:
                print("❌ No se encuentra CLAVE_ACCESO en", archivo_txt)
                return (0, 0, 0, 0)
            idx_clave = encabezados.index('CLAVE_ACCESO')
            claves = []
            lineas = []
            for linea in f:
                datos = linea.strip().split('\t')
                lineas.append(linea)
                if len(datos) > idx_clave:
                    clave = datos[idx_clave].strip()
                    if clave and len(clave) > 10:
                        claves.append(clave)
        print(f"📋 Documentos a procesar: {len(claves)}")
        resultados = {
            'con_comprobante': 0,
            'sin_comprobante': 0,
            'errores': 0
        }
        with open(archivo_reporte, mode='w', newline='', encoding='utf-8') as f_reporte:
            writer = csv.writer(f_reporte)
            writer.writerow(["N°", "RUC_EMISOR", "RAZON_SOCIAL_EMISOR", "TIPO_COMPROBANTE", "FECHA_AUTORIZACION", "IDENTIFICACION_RECEPTOR", "CLAVE_ACCESO", "ESTADO", "TIPO_ARCHIVO"])
            for i, clave in enumerate(claves, 1):
                datos = lineas[i-1].strip().split('\t')
                resultado = consultar_sri_actualizado(clave, carpeta_salida)
                if resultado == 'con_comprobante':
                    resultados['con_comprobante'] += 1
                    print(f"\n📄 [{i}/{len(claves)}] {clave}")
                    print("   ✅ Comprobante XML guardado")
                    estado = "CON_COMPROBANTE"
                elif resultado == 'sin_comprobante':
                    resultados['sin_comprobante'] += 1
                    print(f"\n📄 [{i}/{len(claves)}] {clave}")
                    print("   ⚠️  Autorizado pero sin XML descargable")
                    estado = "AUTORIZADO_SIN_XML"
                else:
                    resultados['errores'] += 1
                    print(f"\n📄 [{i}/{len(claves)}] {clave}")
                    print("   ❌ Error en la consulta")
                    estado = "ERROR"
                ruc_emisor = datos[0] if len(datos) > 0 else ""
                razon_social = datos[1] if len(datos) > 1 else ""
                tipo_comprobante = datos[2] if len(datos) > 2 else ""
                fecha_autorizacion = datos[5] if len(datos) > 5 else ""
                identificacion_receptor = datos[7] if len(datos) > 7 else ""
                writer.writerow([i, ruc_emisor, razon_social, tipo_comprobante, fecha_autorizacion, identificacion_receptor, clave, estado, tipo_archivo])
                time.sleep(0.5)
        print(f"\n🎉 PROCESAMIENTO COMPLETADO para {archivo_txt} ({tipo_archivo})")
        print("=" * 40)
        print(f"📄 Total procesados: {len(claves)}")
        print(f"✅ Con comprobante: {resultados['con_comprobante']}")
        print(f"⚠️  Sin comprobante: {resultados['sin_comprobante']}")
        print(f"❌ Errores: {resultados['errores']}")
        print(f"📝 Reporte detallado guardado en: {archivo_reporte}")
        print("\n💡 INFORMACIÓN IMPORTANTE:")
        print("El SRI puede no devolver el XML por varias razones:")
        print("- Documentos muy recientes")
        print("- Restricciones del emisor")
        print("- Cambios en el servicio web")
        return (len(claves), resultados['con_comprobante'], resultados['sin_comprobante'], resultados['errores'])

    # Procesamiento paralelo de archivos TXT
    with ThreadPoolExecutor() as executor:
        futuros = {executor.submit(procesar_archivo, archivo_txt): archivo_txt for archivo_txt in archivos_txt}
        for futuro in as_completed(futuros):
            claves, con_comprobante, sin_comprobante, errores = futuro.result()
            total_claves += claves
            total_con_comprobante += con_comprobante
            total_sin_comprobante += sin_comprobante
            total_errores += errores

    tiempo_fin = time.time()
    print("\n=== RESUMEN GLOBAL ===")
    print(f"Total archivos procesados: {len(archivos_txt)}")
    print(f"Total claves procesadas: {total_claves}")
    print(f"Total con comprobante: {total_con_comprobante}")
    print(f"Total sin comprobante: {total_sin_comprobante}")
    print(f"Total errores: {total_errores}")
    print(f"Tiempo total de ejecución: {tiempo_fin - tiempo_inicio:.2f} segundos")

def consultar_sri_actualizado(clave, carpeta_salida):
    # Hace la consulta al SRI usando la clave de acceso.
    # Guarda la respuesta XML y llama a la función que analiza la respuesta.
    soap_request = f"""<soapenv:Envelope xmlns:soapenv='http://schemas.xmlsoap.org/soap/envelope/' xmlns:ec='http://ec.gob.sri.ws.autorizacion'>
   <soapenv:Header/>
   <soapenv:Body>
      <ec:autorizacionComprobante>
         <claveAccesoComprobante>{clave}</claveAccesoComprobante>
      </ec:autorizacionComprobante>
   </soapenv:Body>
</soapenv:Envelope>"""
    
    try:
        response = requests.post(
            "https://cel.sri.gob.ec/comprobantes-electronicos-ws/AutorizacionComprobantesOffline",
            data=soap_request,
            headers={'Content-Type': 'text/xml'},
            timeout=15
        )
        
        if response.status_code != 200:
            return 'error'
        
        # Guardar respuesta completa para análisis
        with open(f"{carpeta_salida}/{clave}_respuesta.xml", "w", encoding="utf-8") as f:
            f.write(response.text)
        
        # Analizar la nueva estructura de respuesta
        return analizar_respuesta_sri(response.text, clave, carpeta_salida)
        
    except Exception as e:
        print(f"   🔌 Error: {e}")
        return 'error'

def analizar_respuesta_sri(xml_respuesta, clave, carpeta_salida):
    # Analiza el XML de respuesta del SRI.
    # Busca si el documento está autorizado y si hay comprobante descargable.
    # Si encuentra el comprobante, lo guarda como archivo XML.
    try:
        import re
        numero_comprobantes = None
        match = re.search(r'<numeroComprobantes>(\d+)</numeroComprobantes>', xml_respuesta)
        if match:
            numero_comprobantes = match.group(1)

        import shutil
        if numero_comprobantes is not None and numero_comprobantes.isdigit():
            if int(numero_comprobantes) > 0:
                # Mover a con_comprobante
                con_comprobante_dir = os.path.join(carpeta_salida, "con_comprobante")
                if not os.path.exists(con_comprobante_dir):
                    os.makedirs(con_comprobante_dir)
                origen = f"{carpeta_salida}/{clave}_respuesta.xml"
                destino = os.path.join(con_comprobante_dir, f"{clave}_respuesta.xml")
                if os.path.exists(origen):
                    shutil.move(origen, destino)
                return 'con_comprobante'
            else:
                # Mover a sin_comprobante
                sin_comprobante_dir = os.path.join(carpeta_salida, "sin_comprobante")
                if not os.path.exists(sin_comprobante_dir):
                    os.makedirs(sin_comprobante_dir)
                origen = f"{carpeta_salida}/{clave}_respuesta.xml"
                destino = os.path.join(sin_comprobante_dir, f"{clave}_respuesta.xml")
                if os.path.exists(origen):
                    shutil.move(origen, destino)
                return 'sin_comprobante'
        # Si no se encontró el campo, usar el análisis alternativo
        return analizar_respuesta_alternativa(xml_respuesta, clave, carpeta_salida)
    except Exception as e:
        print(f"   ❌ Error análisis: {e}")
        return 'error'

def analizar_respuesta_alternativa(xml_respuesta, clave, carpeta_salida):
    # Si la respuesta no tiene la estructura esperada, busca patrones de texto.
    # Determina si el documento está autorizado aunque no haya comprobante.
    try:
        # Buscar patrones específicos en la respuesta
        import shutil
        sin_comprobante_dir = os.path.join(carpeta_salida, "sin_comprobante")
        if not os.path.exists(sin_comprobante_dir):
            os.makedirs(sin_comprobante_dir)
        origen = f"{carpeta_salida}/{clave}_respuesta.xml"
        destino = os.path.join(sin_comprobante_dir, f"{clave}_respuesta.xml")
        if os.path.exists(origen):
            shutil.move(origen, destino)
        if 'claveAccesoConsultada' in xml_respuesta:
            print("   ℹ️  Respuesta con estructura alternativa")
            return 'sin_comprobante'
        elif 'AUTORIZADO' in xml_respuesta:
            print("   ℹ️  Documento autorizado pero sin XML descargable")
            return 'sin_comprobante'
        else:
            print("   ❓ Estructura de respuesta no reconocida")
            return 'error'
    except Exception as e:
        print(f"   ❌ Error en análisis alternativo: {e}")
        return 'error'

# Bloque adicional para procesar XML y generar matriz
def procesar_xml_a_matriz():
    carpeta_xml = "data/output"
    matriz = []

    for archivo in os.listdir(carpeta_xml):
        if archivo.endswith(".xml"):
            ruta = os.path.join(carpeta_xml, archivo)
            tree = ET.parse(ruta)
            root = tree.getroot()
            # Extrae los datos que necesitas, por ejemplo:
            clave = root.findtext(".//claveAcceso")
            emisor = root.findtext(".//razonSocial")
            fecha = root.findtext(".//fechaAutorizacion")
            # Agrega los datos a la matriz
            matriz.append([clave, emisor, fecha])

    # Ahora 'matriz' contiene los datos de todos los XML
    return matriz

if __name__ == "__main__":
    main()
    # Procesar XML a matriz (descomentar si es necesario)
    # matriz_resultante = procesar_xml_a_matriz()
    # print(matriz_resultante)