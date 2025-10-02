# Simulador de Rede de Filas - T1 SMA

## Descrição

Este simulador implementa um sistema de simulação de redes de filas com topologia arbitrária. O simulador suporta:

## Estrutura dos Arquivos

- `Network_Simulator.py` - Módulo principal com as classes e funções de simulação
- `simulador_completo.py` - Script principal para execução da simulação
- `network_model_trabalho.yml` - Modelo específico do trabalho (baseado no diagrama fornecido)

## Dependências

```bash
pip3 install PyYAML
```

## Como Usar

### Execução Básica

```bash
python3 simulador_completo.py network_model_trabalho.yml
```

### Execução com Parâmetros Personalizados

```bash
python3 simulador_completo.py network_model_trabalho.yml --randoms 100000 --seed 123 --output resultados.json
```
