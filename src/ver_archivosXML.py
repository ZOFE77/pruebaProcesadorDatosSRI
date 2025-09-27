import os

def ver_archivos_descargados():
    carpeta = "XML_Descargados"
    
    if not os.path.exists(carpeta):
        print("❌ No existe la carpeta XML_Descargados")
        return
    
    archivos = os.listdir(carpeta)
    archivos_xml = [a for a in archivos if a.endswith('.xml')]
    
    print(f"📂 ARCHIVOS DESCARGADOS ({len(archivos_xml)}):")
    print("=" * 50)
    
    for i, archivo in enumerate(archivos_xml, 1):
        ruta_completa = os.path.join(carpeta, archivo)
        tamaño = os.path.getsize(ruta_completa)
        print(f"{i:2d}. {archivo} ({tamaño} bytes)")
    
    print("=" * 50)
    print(f"Total: {len(archivos_xml)} archivos XML")

if __name__ == "__main__":
    ver_archivos_descargados()