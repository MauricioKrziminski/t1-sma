from Network_Simulator import *
import json
import argparse
import sys
from typing import Dict, Any

def print_simulation_report(results: Dict[str, Any], model_file: str, max_randoms: int, seed: int):
    
    print("\n" + "=" * 80)
    print("SIMULAÇÃO DE REDE DE FILAS - RESULTADOS FINAIS")  
    print("=" * 80)
    print(f"Modelo utilizado: {model_file}")
    print(f"Números aleatórios utilizados: {max_randoms:,}")
    print(f"Semente do gerador: {seed}")
    print(f"TEMPO GLOBAL DA SIMULAÇÃO: {results['total_time']:.4f} unidades de tempo")
    print("=" * 80)
    
    total_served = sum(q['served_clients'] for q in results['queues'].values())
    total_losses = sum(q['losses'] for q in results['queues'].values())
    
    print("\n RESUMO GERAL DO SISTEMA:")
    print(f"Total de clientes atendidos no sistema: {total_served:,}")
    print(f"Total de perdas no sistema: {total_losses:,}")
    if (total_served + total_losses) > 0:
        print(f"Taxa de perda global: {total_losses/(total_served + total_losses)*100:.2f}%")
    else:
        print(f"Taxa de perda global: 0.00%")
    
    print("\n" + "=" * 80)
    print("RESULTADOS DETALHADOS POR FILA")
    print("=" * 80)
    
    for queue_name in sorted(results['queues'].keys()):
        queue_results = results['queues'][queue_name]
        
        print(f"\nFILA {queue_name}:")
        print(f"Configuração: {queue_results['servers']} servidor(es), capacidade {queue_results['capacity']}")
        
        print(f"Estatísticas de Atendimento:")
        print(f"Clientes atendidos: {queue_results['served_clients']:,}")
        print(f"Perdas (bloqueios): {queue_results['losses']:,}")
        
        attempts = queue_results['losses'] + queue_results['served_clients']
        if attempts > 0:
            print(f"Total de chegadas: {attempts:,}")
            print(f"Probabilidade de bloqueio: {queue_results['blocking_prob']:.6f} ({queue_results['blocking_prob']*100:.4f}%)")
        else:
            print(f"Total de chegadas: 0")
            print(f"Probabilidade de bloqueio: 0.000000 (0.0000%)")

        print(f"Utilização dos servidores: {queue_results['utilization']:.6f} ({queue_results['utilization']*100:.4f}%)")
        
        print(f"\nDISTRIBUIÇÃO DE PROBABILIDADES DOS ESTADOS:")
        state_probs = queue_results['state_probs']
        for state, prob in enumerate(state_probs):
            if prob > 1e-6:
                print(f"P({state} clientes na fila) = {prob:.6f} ({prob*100:.4f}%)")
        
        print(f"\nTEMPOS ACUMULADOS POR ESTADO:")
        state_times = queue_results['state_times']
        for state, time in enumerate(state_times):
            if time > 1e-6:
                print(f"Estado {state} clientes: {time:.4f} unidades de tempo")
        
        print("-" * 80)

def save_detailed_results(results: Dict[str, Any], filename: str, model_file: str, max_randoms: int, seed: int):
    
    detailed_results = {
        "simulation_info": {
            "model_file": model_file,
            "max_randoms": max_randoms,
            "seed": seed,
            "total_simulation_time": results['total_time']
        },
        "global_summary": {
            "total_served": sum(q['served_clients'] for q in results['queues'].values()),
            "total_losses": sum(q['losses'] for q in results['queues'].values()),
        },
        "queues": results['queues']
    }
    
    total_attempts = detailed_results["global_summary"]["total_served"] + detailed_results["global_summary"]["total_losses"]
    detailed_results["global_summary"]["global_loss_rate"] = (
        detailed_results["global_summary"]["total_losses"] / total_attempts 
        if total_attempts > 0 else 0.0
    )
    
    with open(filename, 'w', encoding='utf-8') as f:
        json.dump(detailed_results, f, indent=2, ensure_ascii=False)
    
    print(f"Resultados detalhados salvos em: {filename}")

def main():
    parser = argparse.ArgumentParser(
        description='Simulador de Rede de Filas',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Exemplos de uso:
  python3 simulador_completo.py network_model_trabalho.yml
  python3 simulador_completo.py network_model_trabalho.yml --save-json
  python3 simulador_completo.py network_model_trabalho.yml --randoms 50000
        """
    )
    
    parser.add_argument('model_file', help='Arquivo do modelo (.yml ou .json)')
    parser.add_argument('--randoms', type=int, default=100000, 
                       help='Número de números aleatórios (padrão: 100000 conforme trabalho)')
    parser.add_argument('--seed', type=int, default=123,
                       help='Semente para reprodutibilidade (padrão: 123)')
    parser.add_argument('--save-json', action='store_true',
                       help='Também salvar resultados em arquivo JSON')
    parser.add_argument('--output', type=str, default='simulation_results.json',
                       help='Nome do arquivo JSON (só usado com --save-json)')
    parser.add_argument('--quiet', action='store_true',
                       help='Modo silencioso (só gera JSON sem relatório na tela)')
    
    args = parser.parse_args()
    
    try:
        if not args.quiet:
            print(f"Carregando modelo de: {args.model_file}")
        
        model = load_model(args.model_file)
        
        if not args.quiet:
            print(f"Modelo carregado com {len(model.queues)} filas")
            print("Iniciando simulação...")
        
        rng = LCG(seed=args.seed)
        
        results = simulate_network(model, rng, max_randoms=args.randoms)
        
        if not args.quiet:
            print("Simulação concluída!")
            
            print_simulation_report(results, args.model_file, args.randoms, args.seed)
        
        if args.save_json:
            save_detailed_results(results, args.output, args.model_file, args.randoms, args.seed)
            if not args.quiet:
                print(f"\nResultados também salvos em: {args.output}")
        elif args.quiet:
            save_detailed_results(results, args.output, args.model_file, args.randoms, args.seed)
        
        if not args.quiet:
            print("\n" + "=" * 80)
            print("SIMULAÇÃO FINALIZADA COM SUCESSO!")
            print("=" * 80)
    
    except FileNotFoundError:
        print(f"Erro: Arquivo '{args.model_file}' não encontrado.")
        sys.exit(1)
    except Exception as e:
        print(f"Erro durante a simulação: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()