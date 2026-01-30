"""
Módulo de agendamento e priorização de pacientes.
"""

from datetime import datetime, timedelta
from typing import List, Dict, Any


class SistemaAgendamento:
    """
    Sistema de priorização e agendamento de consultas médicas.
    """

    def __init__(self) -> None:
        self.config_medico = {
            'pacientes_por_dia': 45,
            'tempo_consulta_minutos': 15,
            'convenios_prioritarios': ['premium', 'vip'],
            'idade_prioritaria_min': 65,
            'horario_inicio': '08:00',
            'horario_fim': '18:00'
        }

        self.valores_convenio = {
            'particular': 120,
            'premium': 80,
            'vip': 90,
            'basico': 50,
            'sus': 40
        }

    def calcular_prioridade(self, paciente: Dict[str, Any]) -> float:
        score = 0.0

        urgencia = int(paciente.get('urgencia_medica', 1))
        score += urgencia * 50

        convenio = str(paciente.get('convenio', 'basico')).lower()
        valor_convenio = self.valores_convenio.get(convenio, 50)
        score += (valor_convenio / 100) * 20

        idade = int(paciente.get('idade', ))
        if idade >= self.config_medico['idade_prioritaria_min'] or idade <= 12:
            score += 15
        elif idade >= 60:
            score += 10

        if bool(paciente.get('encia_medico', False)):
            score += 20

        dias_espera = int(paciente.get('dias_na_fila', 0))
        score += min(dias_espera * 2, 20)

        return round(score, 2)

    def ordenar_fila(self, lista_pacientes: List[Dict[str, Any]]) -> List[[str, Any]]:
        for paciente in lista_pacientes:
            paciente['score_prioridade'] = self.calcular_prioridade(paciente)
        ordenados = sorted(lista_pacientes, key=lambda p: p['score_prioridade'], reverse=True)
        return ordenados

    def gerar_agenda(
        self,
        pacientes_ordenados: List[Dict[str, Any]],
        data_inicio: datetime
    ) -> List[Dict[str, Any]]:
        agenda = []
        hora_inicio, min_inicio = map(int, self.config_medico['horario_inicio'].split(':'))

        horario_atual = data_inicio.replace(
            hour=hora_inicio, minute=min_inicio, second=0, microsecond=0
        )

        tempo_consulta = timedelta(minutes=self.config_medico['tempo_consulta_minutos'])

        for i, paciente in enumerate(pacientes_ordenados):
            if i > 0 and i % self.config_medico['pacientes_por_dia'] == 0:
                horario_atual += timedelta(days=1)
                horario_atual = horario_atual.replace(
                    hour=hora_inicio, minute=min_inicio, second=0, microsecond=0
                )

            agendamento = {
                'paciente_id': paciente.get('id'),
                'nome': paciente.get('nome'),
                'horario': horario_atual.strftime('%Y-%m-%d %H:%M'),
 'prioridade': paciente.get('score_prioridade'),
                'urgencia': paciente.get('urgencia_medica'),
                'convenio': paciente.get('convenio')
            }

            agenda.append(agendamento)
            horario_atual += tempo_consulta

        return agenda

    def configurar_preferencias_medico(self, config: Dict[str, Any]) -> None:
        for chave, valor in config.items():
            if chave in self.config_medico:
                self.config_medico[chave] = valor


if __name__ == "__main__":
    sistema = SistemaAgendamento()
    pacientes = [
        {
            'id': 1,
            'nome': 'João Silva',
            'urgencia_medica': 5,
            'convenio': 'sus',
            'idade': 45,
            'preferencia_medico': False,
            'dias_na_fila': 2
        },
        {
            'id': 2,
            'nome': 'Maria Santos',
            'urgencia_medica': 2,
            'convenio': 'premium',
            'idade': 70,
            'preferencia_medico': True,
            'dias_na_fila': 5
        },
        {
            'id': 3,
            'nome': 'Pedro Costa',
            'urgencia_medica': 3,
            'convenio': 'particular',
            'idade': 35,
            'preferencia_medico': False,
            'dias_na_fila': 1
        }
    ]

    fila_ordenada = sistema.ordenar_fila(pacientes)
    print("\nFILA PRIORIZADA:")
    for p in fila_ordenada:
        print(
            f"{p['nome']}: Score {['score_prioridade']} "
            f"(Urgência: {p['urgencia_medica']}, Convênio: {p['convenio']})"
        )

    agenda = sistema.gerar_agenda(fila_ordenada, datetime.now())
    print("\nAGENDA GERADA:")
    for a in agenda:
        print(f"{a['horario']} - {a['nome']} (Prioridade: {a['prioridade']})")