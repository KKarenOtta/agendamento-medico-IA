SISTEMA DE TRIAGEM AGENDAMENTO MÉDICO - Estudo

agendamento-medico-IA/
├── app.py              # Servidor Flask (API REST)
├── triagem.py          # Sistema de classificação de urgência
├── agendamento.py      # Sistema de priorização de fila
├── chatbot.py          # Chatbot para coleta de sintomas
├── models/             # Modelos ML treinados (.pkl)
├── data/               # Dados de treinamento
└── templates/          # Interface HTML

*Fluxo da Aplicação*
Paciente acessa → Interface web (index.html)
Chatbot coleta sintomas → chatbot.py 
Sistema classifica urgência → triagem.py 
Paciente entra na fila → app.py armazena dados
Sistema prioriza → agendamento.py calcula scores
Agenda é gerada → Horários distribuídos por prioridade
