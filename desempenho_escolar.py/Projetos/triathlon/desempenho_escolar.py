import requests
import json
import re
import pandas as pd
import io
import os

# --- CONFIGURAÇÕES ---
# Caminho onde o arquivo CSV será salvo localmente
OUTPUT_PATH = r"C:\Users\joaot\Documents\Python\triathlon\desempenho_escolar_normalizado.csv"

SPREADSHEET_ID = "1YPe6FN_1cLJWYNWhGmbVsu9P5uJVTvJKGdBz7TuhN5A"  # ID da sua planilha
SHEET_ID = "0"  # geralmente "0" é a primeira aba

# Consulta GQL (ajuste conforme as colunas da sua planilha)
GQL_QUERY = "select A,B,C,D,E,F,G,H,I where A is not null"

# Ajuste os nomes das colunas conforme sua aba “Desempenho Escolar”
COLUMNS = ["Nome", "Português", "Matemática", "Ciências", "História", "Geografia", "Artes", "Educação Física", "Média"]


# --- FUNÇÕES ---

def get_sheet_data_via_gql():
    """Lê os dados da planilha Google usando a API de visualização (GQL)."""
    url = f"https://spreadsheets.google.com/tq?key={SPREADSHEET_ID}&gid={SHEET_ID}&tq={GQL_QUERY}"
    print(f"Lendo planilha: {url}")

    try:
        response = requests.get(url)
        response.raise_for_status()

        match = re.search(r"google\.visualization\.Query\.setResponse\((.*)\);", response.text, re.DOTALL)
        if not match:
            raise ValueError("Erro ao extrair JSON da resposta GQL.")

        data = json.loads(match.group(1))
        rows = data["table"]["rows"]
        return [[c.get("v") for c in r.get("c", [])] for r in rows]

    except Exception as e:
        print(f"Erro ao ler a planilha: {e}")
        return None


def normalize_subject_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Normaliza colunas de matérias para valores numéricos."""
    equivalencia = {
        "A": 10.0, "Excelente": 10.0, "Plenamente satisfatório": 10.0,
        "Aprovado médio superior": 9.0,
        "A-": 8.75, "B+": 8.75, "Ótimo": 8.75, "Muito bom": 8.75,
        "Aprovado médio inferior": 8.0,
        "B": 7.5, "Bom": 7.5, "Significativo": 7.5,
        "C+": 6.25, "Regular para bom": 6.25,
        "C": 5.0, "Satisfatório": 5.0, "Regular": 5.0,
        "C-": 3.75, "D+": 3.75, "Promovido parcialmente": 3.75,
        "D": 2.5, "Sofrível": 2.5,
        "D-": 1.25, "E+": 1.25,
        "E": 0.0, "Insatisfatório": 0.0
    }

    def convert_value(v):
        if pd.isna(v):
            return None
        v = str(v).strip().replace(",", ".")
        if v.replace(".", "", 1).isdigit():
            return float(v)
        return equivalencia.get(v, None)

    for col in df.columns:
        if col not in ["Nome", "Média"]:
            df[col] = df[col].apply(convert_value)

    df["Média"] = df.drop(columns=["Nome", "Média"], errors="ignore").mean(axis=1).round(2)
    print("Colunas normalizadas com sucesso!")
    return df


def etl_main():
    print("Iniciando ETL (GQL -> CSV local)...")
    data = get_sheet_data_via_gql()
    if not data:
        print("Nenhum dado obtido da planilha. Verifique o ID e o GQL.")
        return

    df = pd.DataFrame(data, columns=COLUMNS)
    df = normalize_subject_columns(df)
    df.to_csv(OUTPUT_PATH, index=False, encoding="utf-8")
    print(f"Arquivo CSV salvo em: {OUTPUT_PATH}")


if __name__ == "__main__":
    etl_main()
