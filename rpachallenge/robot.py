import logging
import os
import time
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from pathlib import Path

import pandas as pd
from selenium import webdriver
from selenium.common.exceptions import (
    NoSuchElementException,
    StaleElementReferenceException,
    TimeoutException,
)
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.remote.webelement import WebElement
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

CHALLENGE_URL = "https://rpachallenge.com/"
DEFAULT_TIMEOUT = 20
DEFAULT_DRIVER_RETRIES = 3

FIELD_LOCATORS: dict[str, list[tuple[str, str]]] = {
    "First Name": [
        (By.CSS_SELECTOR, "input[ng-reflect-name='labelFirstName']"),
        (By.NAME, "labelFirstName"),
        (
            By.XPATH,
            "//label[contains(., 'First Name')]/following::input[@type='text'][1]",
        ),
    ],
    "Last Name": [
        (By.CSS_SELECTOR, "input[ng-reflect-name='labelLastName']"),
        (By.NAME, "labelLastName"),
    ],
    "Company Name": [
        (By.CSS_SELECTOR, "input[ng-reflect-name='labelCompanyName']"),
        (By.NAME, "labelCompanyName"),
    ],
    "Role in Company": [
        (By.CSS_SELECTOR, "input[ng-reflect-name='labelRole']"),
        (By.NAME, "labelRole"),
    ],
    "Address": [
        (By.CSS_SELECTOR, "input[ng-reflect-name='labelAddress']"),
        (By.NAME, "labelAddress"),
    ],
    "Email": [
        (By.CSS_SELECTOR, "input[ng-reflect-name='labelEmail']"),
        (By.NAME, "labelEmail"),
    ],
    "Phone Number": [
        (By.CSS_SELECTOR, "input[ng-reflect-name='labelPhone']"),
        (By.NAME, "labelPhone"),
    ],
}

LOGGER = logging.getLogger("rpachallenge")


@dataclass
class WorkflowConfig:
    """User-supplied configuration for a workflow execution."""

    data_source: str | Path | None = None
    limit: int | None = None
    headless: bool = False
    dry_run: bool = False
    driver_retries: int = DEFAULT_DRIVER_RETRIES


@dataclass
class WorkflowResult:
    """Return value emitted after a workflow completes."""

    banner: str | None = None
    failures: list[tuple[int, str]] = field(default_factory=list)
    status: str = "pending"
    details: str | None = None


class Reporter:
    """Interface used to surface workflow progress to UIs."""

    def start_step(self, title: str) -> None:  # pragma: no cover - interface only
        pass

    def info(self, message: str) -> None:  # pragma: no cover - interface only
        pass

    def success(self, message: str) -> None:  # pragma: no cover - interface only
        pass

    def failure(self, message: str) -> None:  # pragma: no cover - interface only
        pass

    def progress(self, current: int, total: int, message: str) -> None:  # pragma: no cover
        pass

    def final(self, message: str) -> None:  # pragma: no cover - interface only
        pass


class NullReporter(Reporter):
    """Default reporter that does nothing."""

    def start_step(self, title: str) -> None:
        return

    def info(self, message: str) -> None:
        return

    def success(self, message: str) -> None:
        return

    def failure(self, message: str) -> None:
        return

    def progress(self, current: int, total: int, message: str) -> None:
        return

    def final(self, message: str) -> None:
        return


def load_dataset(source: str | Path | None = None) -> list[dict[str, str]]:
    """Read the spreadsheet and convert it into a list of dictionaries."""
    data_frame = pd.read_excel(source)
    data_frame.rename(columns=lambda col: str(col).strip(), inplace=True)
    missing = [column for column in FIELD_LOCATORS if column not in data_frame.columns]
    if missing:
        joined = ", ".join(missing)
        raise ValueError(f"Planilha sem as colunas obrigatorias: {joined}")
    data_frame = data_frame.fillna("")
    return data_frame.to_dict(orient="records")


def ensure_url_reachable(url: str, timeout: int = 5) -> None:
    """Raise ConnectionError if the given URL cannot be reached within the timeout."""
    try:
        with urllib.request.urlopen(url, timeout=timeout):
            return
    except urllib.error.URLError as exc:
        raise ConnectionError(f"Nao foi possivel acessar {url}") from exc


def setup_logging(level: str) -> None:
    """Configure basic logging with time, level, and message."""
    logging.basicConfig(
        level=getattr(logging, level.upper(), logging.INFO),
        format="%(asctime)s | %(levelname)s | %(message)s",
    )
    LOGGER.setLevel(getattr(logging, level.upper(), logging.INFO))


def create_driver(headless: bool = False, retries: int = DEFAULT_DRIVER_RETRIES) -> webdriver.Chrome:
    """Create a Chrome WebDriver instance with basic retry logic."""
    options = Options()
    chrome_binary = os.getenv("CHROME_BINARY")
    if chrome_binary:
        options.binary_location = chrome_binary
    if headless:
        options.add_argument("--headless=new")
    options.add_argument("--start-maximized")
    options.add_argument("--disable-gpu")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--no-sandbox")
    chromedriver_path = os.getenv("CHROMEDRIVER_PATH")
    service = Service(executable_path=chromedriver_path) if chromedriver_path else None
    last_exc: Exception | None = None
    for attempt in range(1, retries + 1):
        try:
            driver = webdriver.Chrome(options=options, service=service)
            LOGGER.info("Created Chrome WebDriver on attempt %s", attempt)
            return driver
        except Exception as exc:
            last_exc = exc
            LOGGER.warning(
                "Failed to create WebDriver on attempt %s/%s: %s",
                attempt,
                retries,
                exc,
            )
            time.sleep(min(5, attempt))
    raise RuntimeError("Nao foi possivel criar o Chrome WebDriver") from last_exc


def start_challenge(driver: webdriver.Chrome) -> None:
    """Navigate to the challenge and click the start button."""
    driver.get(CHALLENGE_URL)
    wait = WebDriverWait(driver, DEFAULT_TIMEOUT)
    start_button = wait.until(
        EC.element_to_be_clickable((By.XPATH, "//button[contains(., 'Start')]"))
    )
    start_button.click()
    wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, "form")))


def fill_form(driver: webdriver.Chrome, record: dict[str, str]) -> None:
    """Populate all fields with the current record and submit the form."""
    wait = WebDriverWait(driver, DEFAULT_TIMEOUT)
    for label, locator_options in FIELD_LOCATORS.items():
        input_field = wait_for_clickable(wait, locator_options)
        input_field.clear()
        input_field.send_keys(str(record[label]))
    submit_button = wait.until(
        EC.element_to_be_clickable((By.XPATH, "//input[@type='submit']"))
    )
    submit_button.click()
    wait_for_form_reset(driver)


def wait_for_form_reset(driver: webdriver.Chrome) -> None:
    """Wait until the first field is cleared, signaling that the form is ready."""
    wait = WebDriverWait(driver, DEFAULT_TIMEOUT)
    first_field_locator = (
        By.CSS_SELECTOR,
        "input[ng-reflect-name='labelFirstName'], input[name='labelFirstName']",
    )

    def form_is_cleared(_driver: webdriver.Chrome) -> bool:
        try:
            element = _driver.find_element(*first_field_locator)
        except NoSuchElementException:
            return True
        try:
            return element.get_attribute("value") == ""
        except StaleElementReferenceException:
            return False

    wait.until(form_is_cleared)


def wait_for_clickable(
    wait: WebDriverWait, locator_options: list[tuple[str, str]]
) -> WebElement:
    """Try a list of locators until one becomes clickable."""
    last_exc: Exception | None = None
    for locator in locator_options:
        try:
            return wait.until(EC.element_to_be_clickable(locator))
        except TimeoutException as exc:
            last_exc = exc
    raise TimeoutException("Unable to locate element using provided selectors") from last_exc


def collect_score(driver: webdriver.Chrome) -> str | None:
    """Parse the completion banner and return a formatted success message, if present."""
    wait = WebDriverWait(driver, DEFAULT_TIMEOUT)
    try:
        banner = wait.until(
            EC.visibility_of_element_located((By.CSS_SELECTOR, "div.message2"))
        )
    except TimeoutException:
        return None
    raw_text = banner.text.strip()
    if "success rate" in raw_text.lower():
        try:
            percentage_part = raw_text.split("success rate is", 1)[1].strip()
            percentage, rest = percentage_part.split("%", 1)
            fields_part = rest.split("fields", 1)[0]
            fields_numbers = "".join(ch for ch in fields_part if ch.isdigit() or ch == " ")
            numbers = [int(num) for num in fields_numbers.split() if num.isdigit()]
            if len(numbers) >= 2:
                filled, total = numbers[0], numbers[1]
            else:
                filled = total = numbers[0]
            milliseconds = "".join(filter(str.isdigit, raw_text.split("in", 1)[1]))
            seconds = int(milliseconds) / 1000 if milliseconds else None
            tempo = f"{seconds:.2f} segundos" if seconds is not None else "tempo nao informado"
            return f"Taxa de sucesso: {percentage.strip()}% ({filled}/{total} campos) em {tempo}"
        except Exception:  # noqa: BLE001 - fallback to raw text
            return raw_text
    return raw_text


def run_workflow(
    config: WorkflowConfig, reporter: Reporter | None = None
) -> WorkflowResult:
    """Execute an end-to-end automation run using the supplied configuration."""
    reporter = reporter or NullReporter()
    result = WorkflowResult()

    if not config.data_source:
        message = "Um arquivo XLSX precisa ser informado."
        reporter.failure(message)
        reporter.final(message)
        raise ValueError(message)

    data_source: str | Path | None = config.data_source

    reporter.start_step("Preparando dados")
    try:
        if isinstance(data_source, str) and data_source.startswith(("http://", "https://")):
            reporter.info(f"Validando acesso a {data_source}")
            ensure_url_reachable(data_source)
        LOGGER.info("Carregando planilha de %s", data_source)
        records = load_dataset(data_source)
        if config.limit:
            records = records[: config.limit]
        reporter.success(f"{len(records)} registro(s) carregado(s)")
    except Exception as exc:
        reporter.failure(str(exc))
        reporter.final(str(exc))
        raise

    if not records:
        message = "Planilha vazia, nada para enviar."
        reporter.failure(message)
        reporter.final(message)
        LOGGER.warning(message)
        result.status = "empty"
        result.details = message
        return result

    reporter.start_step("Validando parametros")
    reporter.success("Parametros validados.")

    reporter.start_step("Checando site do desafio")
    try:
        ensure_url_reachable(CHALLENGE_URL)
        reporter.success("Site disponivel.")
    except Exception as exc:
        reporter.failure(str(exc))
        reporter.final(str(exc))
        raise

    if config.dry_run:
        reporter.start_step("Validacao (dry-run)")
        message = "Dry-run concluido. Navegador nao foi iniciado."
        LOGGER.info(message)
        reporter.success(message)
        reporter.final(message)
        result.status = "dry_run"
        result.details = message
        return result

    reporter.start_step("Inicializando navegador")
    driver = create_driver(config.headless, config.driver_retries)
    reporter.success("WebDriver pronto.")
    try:
        start_challenge(driver)
        reporter.start_step("Enviando registros")
        failures: list[tuple[int, str]] = []
        total = len(records)
        for index, record in enumerate(records, start=1):
            try:
                LOGGER.info("Submitting row %s", index)
                reporter.progress(index, total, f"Enviando linha {index}")
                fill_form(driver, record)
            except Exception as exc:
                LOGGER.exception("Failed to submit row %s: %s", index, exc)
                reporter.failure(f"Linha {index} falhou: {exc}")
                failures.append((index, str(exc)))
        result.failures = failures
        if failures:
            reporter.info(f"{len(failures)} linha(s) com erro.")
            LOGGER.warning("Submission completed with %s failures.", len(failures))
            result.status = "completed_with_failures"
        else:
            reporter.success("Todas as linhas foram enviadas.")
            LOGGER.info("All rows submitted successfully.")
            result.status = "completed"

        banner = collect_score(driver)
        if banner:
            reporter.final(banner)
            result.banner = banner
        else:
            message = "Envio concluido, mas o banner de resultado nao foi encontrado."
            reporter.final(message)
            result.details = message
        return result
    finally:
        time.sleep(5)
        driver.quit()
