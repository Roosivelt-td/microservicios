
import streamlit as st
import streamlit.components.v1 as components
import fitz
import hashlib
import base64
from pathlib import Path

# ==========================================
# CONFIGURACIÓN
# ==========================================

st.set_page_config(
    page_title="PDF Selector",
    page_icon="📄",
    layout="wide"
)

# ==========================================
# COMPONENTE
# ==========================================

COMPONENT_DIR = Path(__file__).parent / "pdf_component"

pdf_selector_component = components.declare_component(
    "pdf_page_selector",
    path=str(COMPONENT_DIR.resolve())
)

# ==========================================
# ESTILOS
# ==========================================

st.markdown("""
<style>
.stApp {
    background: #f8fafc;
}

#MainMenu, footer {
    visibility: hidden;
}

.block-container {
    padding-top: 1.5rem;
    max-width: 1500px;
}

.stButton > button,
.stDownloadButton > button {
    background: #eaf7fd;
    color: #287da6;
    border: 1px solid #c8e7f7;
    border-radius: 8px;
    font-weight: 600;
}

.stDownloadButton > button:hover {
    background: #d7f0fc;
    border-color: #8bcce9;
}
</style>
""", unsafe_allow_html=True)


# ==========================================
# PROCESAR PDF
# ==========================================

@st.cache_data(show_spinner=False)
def obtener_paginas(contenido):

    pdf = fitz.open(
        stream=contenido,
        filetype="pdf"
    )

    paginas = []

    for numero in range(len(pdf)):

        pagina = pdf.load_page(numero)

        pix = pagina.get_pixmap(
            matrix=fitz.Matrix(1.5, 1.5),
            alpha=False
        )

        paginas.append({
            "number": numero + 1,
            "image": base64.b64encode(
                pix.tobytes("png")
            ).decode("utf-8")
        })

    total = len(pdf)
    pdf.close()

    return paginas, total


# ==========================================
# GENERAR PDF
# ==========================================

def generar_pdf(contenido, orden):

    original = fitz.open(
        stream=contenido,
        filetype="pdf"
    )

    nuevo = fitz.open()

    for numero in orden:

        nuevo.insert_pdf(
            original,
            from_page=numero,
            to_page=numero
        )

    resultado = nuevo.tobytes(
        garbage=3,
        deflate=True
    )

    nuevo.close()
    original.close()

    return resultado


# ==========================================
# MODAL
# ==========================================

@st.dialog("Seleccionar páginas", width="large")
def selector_pdf(archivo):

    contenido = archivo.getvalue()

    identificador = hashlib.sha256(
        contenido
    ).hexdigest()[:16]

    try:

        paginas, total = obtener_paginas(contenido)

        if total == 0:
            st.error("PDF vacío.")
            return

        # Estado independiente por documento
        if st.session_state.get("documento_id") != identificador:

            st.session_state.documento_id = identificador
            st.session_state.orden_seleccion = []
            st.session_state.seleccion_aceptada = False

        if "orden_seleccion" not in st.session_state:
            st.session_state.orden_seleccion = []

        if "seleccion_aceptada" not in st.session_state:
            st.session_state.seleccion_aceptada = False

        orden = st.session_state.orden_seleccion

        st.caption(
            f"{archivo.name} · {total} páginas"
        )

        # ==================================
        # VISOR
        # ==================================

        resultado = pdf_selector_component(
            pages=paginas,
            selected=orden,
            accepted=st.session_state.seleccion_aceptada,
            key=f"pdf_{identificador}",
            default=None
        )

        # ==================================
        # RECIBIR SOLO AL ACEPTAR
        # ==================================

        if (
            isinstance(resultado, dict)
            and resultado.get("accepted") is True
        ):

            nueva_seleccion = resultado.get(
                "selected", []
            )

            # Validar índices
            nueva_seleccion = [
                int(n)
                for n in nueva_seleccion
                if isinstance(n, (int, float))
                and 0 <= int(n) < total
            ]

            # Evitar duplicados
            nueva_seleccion = list(
                dict.fromkeys(nueva_seleccion)
            )

            st.session_state.orden_seleccion = nueva_seleccion
            st.session_state.seleccion_aceptada = True

        # ==================================
        # EXPORTACIÓN
        # ==================================

        if st.session_state.seleccion_aceptada:

            orden = st.session_state.orden_seleccion

            st.divider()

            st.success(
                f"Selección confirmada: {len(orden)} páginas."
            )

            if orden:

                st.caption(
                    "Orden: " + " → ".join(
                        str(n + 1) for n in orden
                    )
                )

                resultado_pdf = generar_pdf(
                    contenido,
                    orden
                )

                st.download_button(
                    "Descargar PDF",
                    data=resultado_pdf,
                    file_name="documento_seleccionado.pdf",
                    mime="application/pdf",
                    type="primary",
                    use_container_width=True
                )

            else:

                st.info("No hay páginas seleccionadas.")

    except Exception as error:

        st.error(f"Error al procesar el PDF: {error}")


# ==========================================
# PANTALLA PRINCIPAL
# ==========================================

st.markdown(
    "<h3 style='color:#344054;'>PDF Selector</h3>",
    unsafe_allow_html=True
)

archivo = st.file_uploader(
    "Seleccionar PDF",
    type=["pdf"],
    label_visibility="collapsed"
)

if archivo is not None:
    selector_pdf(archivo)
