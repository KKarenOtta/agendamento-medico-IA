import os
import pickle
import logging
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.ensemble import RandomForestClassifier

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class SistemaTriagem:
    def __init__(self, max_features=150):
        self.vectorizer = TfidfVectorizer(max_features=max_features, ngram_range=(1, 2), min_df=1)
        self.modelo = RandomForestClassifier(n_estimators=100, random_state=42)
        self.treinado = False

    def treinar(self, caminho_dados='data/sintomas_treino.csv'):
        logger.info("Treinando modelo de triagem")
        if not os.path.exists(caminho_dados):
            raise FileNotFoundError(f"Arquivo nao encontrado: {caminho_dados}")
        df = pd.read_csv(caminho_dados)
        if "sintomas" not in df.columns or "nivel_urgencia" not in df.columns:
            raise ValueError("CSV precisa ter colunas: sintomas e nivel_urgencia")
        X = self.vectorizer.fit_transform(df["sintomas"])
        y = df["nivel_urgencia"]
        self.modelo.fit(X, y)
        self.treinado = True
        self.salvar_modelo()
        logger.info("Modelo treinado e salvo")

    def salvar_modelo(self, pasta='models'):
        os.makedirs(pasta, exist_ok=True)
        with open(os.path.join(pasta, 'triagem_modelo.pkl'), 'wb') as f:
            pickle.dump(self.modelo, f)
        with open(os.path.join(pasta, 'triagem_vectorizer.pkl'), 'wb') as f:
            pickle.dump(self.vectorizer, f)

    def carregar_modelo(self, pasta='models'):
        try:
            with open(os.path.join(pasta, 'triagem_modelo.pkl'), 'rb') as f:
                self.modelo = pickle.load(f)
            with open(os.path.join(pasta, 'triagem_vectorizer.pkl'), 'rb') as f:
                self.vectorizer = pickle.load(f)
            self.treinado = True
            logger.info("Modelo carregado")
        except FileNotFoundError:
            logger.warning("Modelo nao encontrado. Treinando...")
            self.treinar()

    def prever_urgencia(self, sintomas):
        if not self.treinado:
            raise RuntimeError("Modelo nao esta treinado")
        texto = sintomas.lower().strip()
        X = self.vectorizer.transform([texto])
        urgencia = self.modelo.predict(X)[0]
        return int(urgencia)
