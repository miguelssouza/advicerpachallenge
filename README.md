AdviceRPA
=========

<p align="center">
  <a href="https://www.python.org/"><img alt="Python" src="https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white"></a>
  <a href="https://streamlit.io/"><img alt="Streamlit" src="https://img.shields.io/badge/Streamlit-App-FF4B4B?logo=streamlit&logoColor=white"></a>
  <a href="https://www.selenium.dev/"><img alt="Selenium" src="https://img.shields.io/badge/Selenium-WebDriver-43B02A?logo=selenium&logoColor=white"></a>
  <a href="https://www.docker.com/"><img alt="Docker" src="https://img.shields.io/badge/Docker-Compose-2496ED?logo=docker&logoColor=white"></a>
</p>

<p align="center">
  <img src="static/img/advice_logo.png" alt="Advice logo" width="180">
</p>

<p align="center"><em>Automatize o RPA Challenge e responda questionários em poucos cliques.</em></p>

Executar com Docker Compose
---------------------------

- Construa e suba: `docker compose up --build`
- Acesse: http://localhost:8501
- O container instala Chromium/Chromedriver e força o modo headless (`DEFAULT_HEADLESS=1`).
- Para alterar o headless, sobrescreva `DEFAULT_HEADLESS` no `docker-compose.yml` ou em `docker compose run`.

Execucao local (sem container)
------------------------------

- Instale Python 3.10+ e as dependencias de `pyproject.toml`.
  - Instale o Poetry (recomendado): `pip install poetry`
  - Dentro da pasta do projeto, instale as depend�ncias: `poetry install`
- Rode: `streamlit run rpachallenge/app.py`
- Se usar navegador sem interface, marque "Executar em modo headless" na UI ou exporte `DEFAULT_HEADLESS=1`.
