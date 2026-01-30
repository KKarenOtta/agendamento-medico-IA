"""
Chatbot para triagem inicial de sintomas.
Coleta informações de forma empática e,
sem fornecer diagnóstico médico.
"""

import os
from typing import List, Dict

from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()


class ChatbotMedico:
    """
    Assistente virtual focado em triagem de sintomas.

    Objetivo:
    - Coletar sintomas, duração, intensidade e fatores de risco.
    - Nunca fornecer diagnóstico definitivo.
    """

    def __init__(self) -> None:
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            raise ValueError("OPENAI_API_KEY não configurada no ambiente (.env).")

        self.client = OpenAI(api_key=api_key)

        self.system_prompt = (
            "Você é um assistente médico virtual especializado em triagem.\n"
            "Seu objetivo é:\n"
            "1. Cumprimentar o paciente com empatia.\n"
            "2. Perguntar sobre os sintomas de forma clara.\n"
            "3. Fazer perguntas de acompanhamento relevantes.\n"
            "4. Coletar: sintomas principais, duração, intensidade, localização, "
            "sinais de alerta (falta de ar intensa, perda de consciência, etc.).\n"
            "5. NÃO dar diagnósticos, nem prometer cura. Sempre deixe claro que "
            "apenas um profissional de saúde pode avaliar presencialmente.\n"
            "6. Em caso de sintomas graves, oriente a buscar pronto atendimento imediatamente.\n"
            "Use português claro, frases curtas e seja respeitos."
        )

        # Histórico em memória (idealmente armazenado por sessão no front/back)
        self.historico: List[Dict[str, str]] = []

    def enviar_mensagem(self, mensagem_usuario: str) -> str:
        """
        Envia mensagem do usuário e retorna resposta do chatbot.
        """
        self.historico.append({"role": "user", "content": mensagem_usuario})

        mensagens = [{"role": "system", "content": self.system_prompt}] + self.historico

        try:
            resposta = self.client.chat.completions.create(
                model="gpt-4o-mini",
 messages=mensagens,
                temperature=0.7,
                max_tokens=400,
            )
            conteudo = resposta.choices[0].message.content
            self.historico.append({"role": "assistant", "content": conteudo})
            return conteudo

        except Exception:
            # Não retornar detalhes técnicos ao usuário final
            return (
                "Tive um problema técnico ao processar sua mensagem agora. "
                "Por favor, tente novamente em alguns instantes."
 )

    def extrair_sintomas(self) -> str:
        """
        Consolida todas as mensagens do usuário em um texto único.
        Útil para enviar ao sistema de triagem.
        """
        mensagens_usuario = [
            msg["content"] for msg in self.historico if msg["role"] == "user"
        ]
        texto_completo = " ".join(mensagens_usuario).strip()
        return texto_completo

    def resetar(self) -> None:
        """Limpa o histórico de conversa."""
        self.historico = []


if __name__ == "__main__":
    bot =botMedico()
    print("Chatbot Médico - digite 'sair' para encerrar.\n")

    while True:
        mensagem = input("Você: ")
        if mensagem.strip().lower() == "sair":
            break
        resposta = bot.enviar_mensagem(mensagem)
        print(f"Bot: {resposta}\n")

    sintomas = bot.extrair_sintomas()
    print(f"\nSintomas coletados (para triagem): {sintomas}")