from fastapi import FastAPI, File, UploadFile, HTTPException
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
import shutil
from pathlib import Path
import os
from datetime import datetime
from typing import List

# Crear instancia de FastAPI
app = FastAPI(title="Sistema de Encuestas", version="1.0.0")

# Crear carpetas necesarias
UPLOAD_DIR = Path("uploads")
UPLOAD_DIR.mkdir(exist_ok=True)

# Crear subcarpetas por tipo
(UPLOAD_DIR / "fotos").mkdir(exist_ok=True)
(UPLOAD_DIR / "excel").mkdir(exist_ok=True)

# Configurar archivos estáticos
if not os.path.exists("static"):
    os.makedirs("static")

@app.get("/", response_class=HTMLResponse)
async def pagina_principal():
    """Página principal con interfaz para subir archivos"""
    html_content = """
    <!DOCTYPE html>
    <html lang="es">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>Sistema de Encuestas</title>
        <style>
            body {
                font-family: Arial, sans-serif;
                max-width: 600px;
                margin: 0 auto;
                padding: 20px;
                background-color: #f5f5f5;
            }
            .container {
                background: white;
                padding: 30px;
                border-radius: 10px;
                box-shadow: 0 2px 10px rgba(0,0,0,0.1);
            }
            h1 {
                color: #333;
                text-align: center;
                margin-bottom: 30px;
            }
            .upload-section {
                margin: 20px 0;
                padding: 20px;
                border: 2px dashed #ddd;
                border-radius: 8px;
                text-align: center;
            }
            .upload-section.dragover {
                border-color: #007bff;
                background-color: #f8f9ff;
            }
            input[type="file"] {
                margin: 10px 0;
                padding: 10px;
                width: 100%;
                border: 1px solid #ddd;
                border-radius: 5px;
            }
            button {
                background-color: #007bff;
                color: white;
                padding: 12px 30px;
                border: none;
                border-radius: 5px;
                cursor: pointer;
                font-size: 16px;
                width: 100%;
                margin-top: 20px;
            }
            button:hover {
                background-color: #0056b3;
            }
            button:disabled {
                background-color: #6c757d;
                cursor: not-allowed;
            }
            .mensaje {
                margin: 15px 0;
                padding: 10px;
                border-radius: 5px;
                text-align: center;
                display: none;
            }
            .success {
                background-color: #d4edda;
                color: #155724;
                border: 1px solid #c3e6cb;
            }
            .error {
                background-color: #f8d7da;
                color: #721c24;
                border: 1px solid #f5c6cb;
            }
            .info {
                background-color: #cce5ff;
                color: #004085;
                padding: 15px;
                border-radius: 5px;
                margin-bottom: 20px;
            }
        </style>
    </head>
    <body>
        <div class="container">
            <h1>📊 Sistema de Encuestas</h1>
            
            <div class="info">
                <strong>Instrucciones:</strong><br>
                1. Selecciona una foto desde tu cámara o galería<br>
                2. Selecciona un archivo Excel (.xlsx, .xls)<br>
                3. Presiona "Enviar Archivos"
            </div>

            <form id="uploadForm" enctype="multipart/form-data">
                <div class="upload-section">
                    <h3>📷 Subir Foto</h3>
                    <input type="file" id="foto" name="foto" accept="image/*" multiple required>
                    <small>Acepta: JPG, PNG, JPEG</small>
                </div>

                <div class="upload-section">
                    <h3>📊 Subir Excel</h3>
                    <input type="file" id="excel" name="excel" accept=".xlsx,.xls">
                    <small>Acepta: XLSX, XLS</small>
                </div>

                <button type="submit" id="submitBtn">🚀 Enviar Archivos</button>
            </form>

            <div id="mensaje" class="mensaje"></div>
        </div>

        <script>
            document.getElementById('uploadForm').addEventListener('submit', async function(e) {
                e.preventDefault();
                
                const submitBtn = document.getElementById('submitBtn');
                const mensaje = document.getElementById('mensaje');
                const foto = document.getElementById('foto').files[0];
                const excel = document.getElementById('excel').files[0];

                // Validaciones
                if (!foto && !excel) {
                    mostrarMensaje('Por favor selecciona al menos un archivo', 'error');
                    return;
                }

                // Deshabilitar botón
                submitBtn.disabled = true;
                submitBtn.textContent = '⏳ Enviando...';

                try {
                    const formData = new FormData();
                    if (foto) formData.append('foto', foto);
                    if (excel) formData.append('excel', excel);

                    const response = await fetch('/upload', {
                        method: 'POST',
                        body: formData
                    });

                    const result = await response.json();

                    if (response.ok) {
                        mostrarMensaje('✅ Archivos enviados correctamente', 'success');
                        document.getElementById('uploadForm').reset();
                    } else {
                        mostrarMensaje('❌ Error: ' + result.detail, 'error');
                    }
                } catch (error) {
                    mostrarMensaje('❌ Error de conexión: ' + error.message, 'error');
                } finally {
                    submitBtn.disabled = false;
                    submitBtn.textContent = '🚀 Enviar Archivos';
                }
            });

            function mostrarMensaje(texto, tipo) {
                const mensaje = document.getElementById('mensaje');
                mensaje.textContent = texto;
                mensaje.className = 'mensaje ' + tipo;
                mensaje.style.display = 'block';
                
                setTimeout(() => {
                    mensaje.style.display = 'none';
                }, 5000);
            }
        </script>
    </body>
    </html>
    """
    return html_content

@app.post("/upload")
async def subir_archivos(foto: UploadFile = File(None), excel: UploadFile = File(None)):
    """Endpoint para recibir archivos de los encuestadores"""
    
    if not foto and not excel:
        raise HTTPException(status_code=400, detail="Debe subir al menos un archivo")
    
    archivos_guardados = []
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    
    try:
        # Procesar foto
        if foto:
            # Validar tipo de archivo
            if not foto.content_type.startswith('image/'):
                raise HTTPException(status_code=400, detail="El archivo debe ser una imagen")
            
            # Crear nombre único
            extension = Path(foto.filename).suffix
            nombre_foto = f"foto_{timestamp}{extension}"
            ruta_foto = UPLOAD_DIR / "fotos" / nombre_foto
            
            # Guardar archivo
            with open(ruta_foto, "wb") as buffer:
                shutil.copyfileobj(foto.file, buffer)
            
            archivos_guardados.append(f"fotos/{nombre_foto}")
        
        # Procesar Excel
        if excel:
            # Validar extensión
            if not excel.filename.endswith(('.xlsx', '.xls')):
                raise HTTPException(status_code=400, detail="El archivo debe ser Excel (.xlsx o .xls)")
            
            # Crear nombre único
            extension = Path(excel.filename).suffix
            nombre_excel = f"excel_{timestamp}{extension}"
            ruta_excel = UPLOAD_DIR / "excel" / nombre_excel
            
            # Guardar archivo
            with open(ruta_excel, "wb") as buffer:
                shutil.copyfileobj(excel.file, buffer)
            
            archivos_guardados.append(f"excel/{nombre_excel}")
        
        return {
            "mensaje": "Archivos guardados correctamente",
            "archivos": archivos_guardados,
            "timestamp": timestamp
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error al guardar archivos: {str(e)}")

@app.get("/archivos")
async def listar_archivos():
    """Endpoint para listar archivos subidos (opcional)"""
    try:
        fotos = list((UPLOAD_DIR / "fotos").glob("*"))
        excel = list((UPLOAD_DIR / "excel").glob("*"))
        
        return {
            "total_fotos": len(fotos),
            "total_excel": len(excel),
            "fotos": [f.name for f in fotos[-10:]],  # Últimas 10
            "excel": [f.name for f in excel[-10:]]   # Últimas 10
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error al listar archivos: {str(e)}")

@app.get("/health")
async def health_check():
    """Endpoint para verificar que el servicio esté funcionando"""
    return {
        "status": "OK",
        "mensaje": "Servicio de encuestas funcionando correctamente",
        "timestamp": datetime.now().isoformat()
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)