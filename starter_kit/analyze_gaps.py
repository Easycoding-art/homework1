import json
import os
import pandas as pd
import matplotlib.pyplot as plt

def analyze_results():
    gaps = ['00', '05', '10', '15', '20', '25', '30']
    data = []
    
    for gap in gaps:
        metrics_path = f"results/gaps/gap_{gap}/metrics.json"
        if os.path.exists(metrics_path):
            with open(metrics_path, 'r', encoding='utf-8') as f:
                metrics = json.load(f)
            
            entry_err = metrics.get('entry_count_error', 0)
            exit_err = metrics.get('exit_count_error', 0)
            total_err = entry_err + exit_err
            
            data.append({
                'Длина пропуска': int(gap),
                'Ошибка входов (entry)': entry_err,
                'Ошибка выходов (exit)': exit_err,
                'Суммарная ошибка': total_err
            })
        else:
            print(f"Предупреждение: файл {metrics_path} не найден.")
            
    if not data:
        print("Нет данных для анализа. Убедитесь, что эксперимент успешно завершен.")
        return

    df = pd.DataFrame(data)
    print("Таблица результатов эксперимента:")
    print(df.to_string(index=False))
    
    df.to_csv("results/gaps/gap_experiment_results.csv", index=False, encoding='utf-8')
    print("Таблица сохранена в results/gaps/gap_experiment_results.csv")

    plt.figure(figsize=(10, 6))
    plt.plot(df['Длина пропуска'], df['Суммарная ошибка'], marker='o', linestyle='-', color='b', linewidth=2, label='Суммарная ошибка')
    plt.plot(df['Длина пропуска'], df['Ошибка входов (entry)'], marker='s', linestyle='--', color='r', label='Ошибка входов')
    plt.plot(df['Длина пропуска'], df['Ошибка выходов (exit)'], marker='^', linestyle='--', color='g', label='Ошибка выходов')
    plt.xlabel('Длина пропуска (кадры)')
    plt.ylabel('Ошибка подсчёта')
    plt.title('Зависимость ошибки подсчёта входов/выходов от длины пропуска')
    plt.xticks(df['Длина пропуска'])
    plt.grid(True, linestyle=':', alpha=0.7)
    plt.legend()
    plt.tight_layout()
    plot_path = "results/gaps/gap_experiment_plot.png"
    plt.savefig(plot_path, dpi=300)
    print(f"График сохранен в {plot_path}")
if __name__ == "__main__":
    analyze_results()