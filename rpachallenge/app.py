import os
import tempfile
from pathlib import Path
from typing import Any

import streamlit as st

from robot import Reporter, WorkflowConfig, run_workflow

st.set_page_config(
    page_title="AdviceRPA Console",
    page_icon=":robot_face:",
    layout="wide",
)
st.markdown(
    """
    <style>
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');

        :root {
            --bg: #0f172a;
            --bg-soft: #020617;
            --card: #0b1120;
            --card-soft: #020617;
            --text: #e5e7eb;
            --muted: #9ca3af;
            --accent: #38bdf8;
            --accent-soft: #0ea5e9;
            --danger: #f97373;
            --border: #1f2937;
            --input-bg: #020617;
        }

        * {
            font-family: 'Inter', system-ui, -apple-system, BlinkMacSystemFont, sans-serif;
        }

        .stApp {
            background: radial-gradient(circle at top, #020617 0, #020617 40%, #020617 100%);
            color: var(--text);
        }

        /* HEADER PRINCIPAL */
        .app-header {
            width: 100%;
            padding: 1.2rem 1.5rem;
            border-radius: 18px;
            background: linear-gradient(120deg, #0f172a, #020617);
            border: 1px solid rgba(148, 163, 184, 0.25);
            display: flex;
            align-items: center;
            justify-content: space-between;
            gap: 1.5rem;
            margin-bottom: 1rem;
        }
        .app-header-left {
            display: flex;
            flex-direction: column;
            gap: 0.2rem;
        }
        .app-title {
            font-size: clamp(1.7rem, 2.2vw, 2.1rem);
            font-weight: 700;
            letter-spacing: 0.02em;
            background: linear-gradient(120deg, #38bdf8, #f97316);
            -webkit-background-clip: text;
            color: transparent;
        }
        .app-subtitle {
            font-size: 0.98rem;
            color: var(--muted);
        }
        .app-badge {
            display: inline-flex;
            align-items: center;
            gap: 0.35rem;
            font-size: 0.78rem;
            color: var(--accent);
            background: rgba(56, 189, 248, 0.08);
            border-radius: 999px;
            padding: 0.3rem 0.8rem;
        }

        /* “Ficha” resumo à direita */
        .header-summary {
            display: grid;
            grid-template-columns: repeat(2, minmax(0, auto));
            gap: 0.4rem 1.4rem;
            font-size: 0.8rem;
            color: var(--muted);
        }
        .header-summary span.label {
            text-transform: uppercase;
            letter-spacing: .08em;
            font-size: 0.7rem;
            color: #64748b;
        }
        .header-summary span.value {
            color: #e5e7eb;
            font-weight: 500;
        }

        /* CARDS / CONTÊINERS PRINCIPAIS */
        .panel {
            background: radial-gradient(circle at top left, #0f172a 0, #020617 60%);
            border-radius: 18px;
            border: 1px solid rgba(31, 41, 55, 0.9);
            padding: 1.1rem 1.3rem;
            box-shadow: 0 20px 40px rgba(15, 23, 42, 0.55);
        }

        .panel-title {
            font-size: 0.98rem;
            font-weight: 600;
            margin-bottom: 0.4rem;
        }
        .panel-caption {
            font-size: 0.8rem;
            color: var(--muted);
            margin-bottom: 0.6rem;
        }

        /* INPUTS / LABELS */
        label,
        .stTextInput label,
        .stNumberInput label,
        .stFileUploader label,
        .stCheckbox label {
            color: var(--text) !important;
            font-weight: 500 !important;
            font-size: 0.86rem !important;
        }

        .stTextInput input, .stNumberInput input, textarea {
            background-color: var(--input-bg) !important;
            border-radius: 10px !important;
            border: 1px solid var(--border) !important;
            color: var(--text) !important;
            font-size: 0.9rem !important;
        }

        [data-testid="stFileUploader"] section {
            border-radius: 12px;
            border: 1px dashed rgba(148, 163, 184, 0.65);
            background: rgba(15, 23, 42, 0.75);
        }

        /* BOTÕES – simples, sem truques de opacidade */
        .stButton > button, .stForm button {
            border-radius: 999px !important;
            padding: 0.5rem 1.2rem !important;
            font-weight: 600 !important;
            font-size: 0.9rem !important;
            border: none !important;
            box-shadow: none !important;
        }
        .primary-btn > button {
            background: linear-gradient(120deg, #38bdf8, #f97316) !important;
            color: #0b1120 !important;
        }
        .secondary-btn > button {
            background: #020617 !important;
            color: #e5e7eb !important;
            border: 1px solid rgba(148, 163, 184, 0.6) !important;
        }
        .stButton > button:hover {
            filter: brightness(1.05);
        }

        /* TABS */
        [data-baseweb="tab-list"] {
            gap: 0.25rem;
        }
        [data-baseweb="tab"] {
            border-radius: 999px !important;
            padding: 0.25rem 0.9rem !important;
            font-size: 0.86rem !important;
        }

        /* RODAPÉ */
        footer { visibility: hidden; }
        .custom-footer {
            text-align: center;
            padding: 0.6rem 0;
            font-size: 0.8rem;
            color: #6b7280;
        }
    </style>

    <div class="app-header">
        <div class="app-header-left">
            <div class="app-badge">
                <span>RPA Challenge – Orquestrador</span>
            </div>
            <div class="app-title">AdviceRPA Console</div>
            <div class="app-subtitle">
                Responda questionários de forma eficiente e rápida, com apenas um clique.
            </div>
        </div>
        <div class="header-summary">
            <div>
                <span class="label">Modo de Execução</span><br/>
                <span class="value">Planilha &gt; Navegador</span>
            </div>
            <div>
                <span class="label">Fluxo</span><br/>
                <span class="value">Validação ? Execução</span>
            </div>
            <div>
                <span class="label">Arquivo</span><br/>
                <span class="value">XLSX (RPA Challenge)</span>
            </div>
            <div>
                <span class="label">Relatórios</span><br/>
                <span class="value">Etapas + Falhas por linha</span>
            </div>
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)

if "validation_ok" not in st.session_state:
    st.session_state.validation_ok = False
    st.session_state.validation_message = ""
    st.session_state.uploaded_bytes: bytes | None = None


class StreamlitReporter(Reporter):
    """Reporter that writes workflow progress to a Streamlit container."""

    def __init__(
        self,
        container: st.delta_generator.DeltaGenerator | None = None,
        use_status: bool = True,
        show_steps: bool = True,
        show_logs: bool = True,
        show_final_message: bool = True,
        *_: Any,
        **__: Any,
    ) -> None:
        """Initialize reporter with optional container for logs and progress."""
        self.root = container or st.container()
        self.use_status = use_status
        self.show_steps = show_steps
        self.show_logs = show_logs
        self.show_final_message = show_final_message
        self.current_step: st.delta_generator.DeltaGenerator | None = None
        self.progress_bar = self.root.progress(0.0)
        self.progress_text = self.root.empty()
        self._last_status = "info"

    def start_step(self, title: str) -> None:
        """Start a new step section and reset progress display."""
        if not self.show_steps:
            # In quiet mode we don't render per-step components.
            self.current_step = None
            self._last_status = "info"
            return
        if self.use_status:
            # Use valid Streamlit status state: "running"
            self.current_step = self.root.status(title, state="running", expanded=False)
        else:
            # Simple textual header inside the container
            self.current_step = self.root
            self.current_step.markdown(f"**{title}**")
        self._last_status = "info"

    def info(self, message: str) -> None:
        """Log an informational message for the current step."""
        if not self.show_logs:
            return
        if self.current_step is None:
            if self.use_status:
                # Default to "running" while we stream info logs
                self.current_step = self.root.status("", state="running", expanded=False)
            else:
                self.current_step = self.root
        self.current_step.write(message)
        self._last_status = "info"

    def success(self, message: str) -> None:
        """Log a success message for the current step."""
        if not self.show_logs:
            return
        if self.current_step is None:
            if self.use_status:
                self.current_step = self.root.status("", state="running", expanded=False)
            else:
                self.current_step = self.root
        prefix = "✅ " if not self.use_status else ""
        self.current_step.write(prefix + message)
        self._last_status = "success"

    def failure(self, message: str) -> None:
        """Log a failure message for the current step."""
        if not self.show_logs:
            return
        if self.current_step is None:
            if self.use_status:
                self.current_step = self.root.status("", state="error", expanded=False)
            else:
                self.current_step = self.root
        prefix = "❌ " if not self.use_status else ""
        self.current_step.write(prefix + message)
        self._last_status = "error"

    def progress(self, current: int, total: int, message: str) -> None:
        """Update the progress bar and text for the current step."""
        if total:
            fraction = max(0.0, min(current / total, 1.0))
            self.progress_bar.progress(fraction, text=message)
        if self.show_logs:
            self.progress_text.write(f"[{current}/{total}] {message}")

    def final(self, message: str) -> None:
        """Render the final message for the current step with status styling."""
        if not self.show_final_message:
            return

        if not self.use_status:
            # For plain mode, just write the final message
            target = self.current_step or self.root
            target.write(message)
            return

        if self.current_step is None:
            self.current_step = self.root.status("Resultado", state="running", expanded=False)
        # Update status visual state when supported
        state = (
            "error"
            if self._last_status == "error"
            else "complete"
            if self._last_status == "success"
            else "running"
        )
        update = getattr(self.current_step, "update", None)
        if callable(update):
            update(state=state)
        self.current_step.write(message)


# --------------------------------------------------------------------
# HELPER FUNCTIONS
# --------------------------------------------------------------------
def env_flag(name: str, default: bool = False) -> bool:
    """Read an environment flag as boolean with optional default."""
    raw = os.getenv(name)
    if raw is None:
        return default
    return str(raw).lower() in {"1", "true", "yes", "y", "on"}


def store_upload_bytes(uploaded_file: Any) -> bytes | None:
    """Store uploaded file bytes in session state and return them."""
    if uploaded_file is None:
        return None
    data = uploaded_file.getvalue()
    st.session_state.uploaded_bytes = data
    return data


def write_temp_xlsx(data: bytes) -> Path:
    """Persist bytes into a temporary xlsx file and return its path."""
    tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".xlsx")
    tmp.write(data)
    tmp.flush()
    tmp.close()
    return Path(tmp.name)


with st.sidebar:
    st.markdown("### Fluxo de uso")
    st.markdown(
        "- **Configuração**: selecione a planilha e parâmetros.\n"
        "- **Execução**: dispara o robô com a configuração atual.",
    )
    st.markdown("<div class='custom-footer'>Criado por Miguel Santos.</div>", unsafe_allow_html=True)

tab_config, tab_execution = st.tabs(
    ["Configuração", "Execução"]
)

default_headless = env_flag("DEFAULT_HEADLESS", default=False)

with tab_config:
    with st.container():
        st.markdown(
            "<div class='panel'>"
            "<div class='panel-title'>Entrada de dados</div>"
            "<div class='panel-caption'>Defina o arquivo de origem e os parâmetros do navegador.</div>",
            unsafe_allow_html=True,
        )

        with st.form("advice_rpa_form", clear_on_submit=False):
            uploaded_file = st.file_uploader(
                "Planilha XLSX do RPA Challenge",
                type=["xlsx"],
                help="Use o template com as colunas esperadas (First Name, Last Name, Company Name, etc).",
            )

            col_a, col_b = st.columns(2)
            limit = col_a.number_input(
                "Limite de linhas (0 = todas)",
                min_value=0,
                value=0,
                step=1,
                help="Use para testar apenas parte da planilha em ambiente de homologação.",
            )
            driver_retries = col_b.number_input(
                "Tentativas de iniciar o WebDriver",
                min_value=1,
                value=3,
                step=1,
                help="Tenta recriar o navegador caso a inicialização falhe.",
            )

            headless = st.checkbox(
                "Executar navegador em modo headless",
                value=default_headless,
                help="Recomendado para servidores / containers sem interface gráfica.",
            )

            st.caption(
                "Dica: em ambientes de Docker/Kubernetes, mantenha o headless ativo e valide "
                "sempre antes da execução real."
            )

            col_btn1, col_btn2 = st.columns(2)
            with col_btn1:
                validate_clicked = st.form_submit_button(
                    "Validar configuração",
                    use_container_width=True,
                    type="secondary",
                    help="Executa um dry-run sem envio definitivo.",
                )
            with col_btn2:
                execute_clicked = st.form_submit_button(
                    "Executar robô",
                    use_container_width=True,
                    type="primary",
                    help="Usa a última configuração validada para envio real.",
                )

        st.markdown("</div>", unsafe_allow_html=True)

# Containers para logs na aba de execucao
with tab_execution:
    st.markdown(
        "<div class='panel'><div class='panel-title'>Resposta aos Questionários</div>",
        unsafe_allow_html=True,
    )
    execution_panel = st.container()
    validation_panel = execution_panel
    st.markdown("</div>", unsafe_allow_html=True)

def run_validation(data_bytes: bytes) -> bool:
    """Execute dry-run validation and update session state accordingly."""
    temp_path = write_temp_xlsx(data_bytes)
    # Validation: only progress bar + final message (sem status por etapa)
    reporter = StreamlitReporter(
        validation_panel,
        use_status=False,
        show_steps=False,
        show_logs=False,
        show_final_message=False,  # ocultar mensagem final "Dry-run concluido"
    )

    cfg = WorkflowConfig(
        data_source=temp_path,
        limit=limit or None,
        headless=headless,
        dry_run=True,
        driver_retries=driver_retries,
    )

    try:
        with st.spinner("Executando validação (dry-run)..."):
            result = run_workflow(cfg, reporter)

        ok = result.status == "dry_run"
        st.session_state.validation_ok = ok
        st.session_state.validation_message = (
            "Validação concluída. Pronto para executar."
            if ok
            else "Falha na validação. Revise os erros acima."
        )
        return ok
    except Exception as exc:
        st.session_state.validation_ok = False
        st.session_state.validation_message = "Erro inesperado na validação."
        validation_panel.error(f"Erro durante a validação: {exc}")
        return False
    finally:
        temp_path.unlink(missing_ok=True)


def run_execution(data_bytes: bytes) -> None:
    """Execute the full workflow and surface results in the execution panel."""
    temp_path = write_temp_xlsx(data_bytes)
    # In execution mode, show only global progress bar + final message.
    reporter = StreamlitReporter(
        execution_panel,
        use_status=False,
        show_steps=False,
        show_logs=False,
    )

    cfg = WorkflowConfig(
        data_source=temp_path,
        limit=limit or None,
        headless=headless,
        dry_run=False,
        driver_retries=driver_retries,
    )

    try:
        with st.spinner("Executando o AdviceRPA..."):
            result = run_workflow(cfg, reporter)

        if getattr(result, "failures", None):
            if result.failures:
                failures_table = [
                    {"Linha": idx, "Erro": err} for idx, err in result.failures
                ]
                execution_panel.warning(
                    f"{len(result.failures)} linha(s) apresentaram falha."
                )
                execution_panel.table(failures_table)
            else:
                execution_panel.success("Todas as linhas foram processadas com sucesso.")
    except Exception as exc:
        execution_panel.error(f"A execução falhou: {exc}")
    finally:
        temp_path.unlink(missing_ok=True)



if "last_action" not in st.session_state:
    st.session_state["last_action"] = None

if validate_clicked:
    st.session_state["last_action"] = "validate"
    data = store_upload_bytes(uploaded_file)
    if not data:
        st.toast("Envie uma planilha XLSX para validar.")
    else:
        ok = run_validation(data)
        if ok:
            st.toast(st.session_state.validation_message)
        else:
            st.toast(st.session_state.validation_message)

if execute_clicked:
    st.session_state["last_action"] = "execute"
    data = store_upload_bytes(uploaded_file) or st.session_state.uploaded_bytes
    if not data:
        st.toast("Envie uma planilha para executar.")
    else:
        ok = run_validation(data)
        if ok:
            st.toast(st.session_state.validation_message)
            run_execution(data)
        else:
            st.toast(st.session_state.validation_message)




