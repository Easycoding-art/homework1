import subprocess
import sys
import os
from pathlib import Path

def run_command(cmd, description):
    print(f"Выполнение: {description}")
    print(f"Команда: {' '.join(cmd)}")
    
    try:
        result = subprocess.run(cmd, check=True, text=True)
        print(f"Успешно завершено: {description}")
        return True
    except subprocess.CalledProcessError as e:
        print(f"Ошибка при выполнении: {description}")
        print(f"Код возврата: {e.returncode}")
        return False
    except Exception as e:
        print(f"✗ Исключение: {e}")
        return False

def main():
    python_cmd = sys.executable
    
    prepare_cmd = [
        python_cmd, "-m", "src.prepare_gaps",
        "--data", "../data/debug",
        "--output", "../data/gap_experiment"
    ]
    
    if not run_command(prepare_cmd, "Создание вариантов с пропусками"):
        print("Не удалось подготовить данные.")
        sys.exit(1)

    output_dir = Path("results/gaps")
    output_dir.mkdir(parents=True, exist_ok=True)
    gaps = ['00', '05', '10', '15', '20', '25', '30']
    
    print("Запуск эксперимента с пропусками")
    print(f"Варианты: {', '.join(gaps)}")
    
    success_count = 0
    
    for gap in gaps:
        print(f"# Обработка варианта: gap_{gap}")
        
        data_path = f"../data/gap_experiment/gap_{gap}"
        results_path = f"results/gaps/gap_{gap}"
        
        track_cmd = [
            python_cmd, "-m", "src.main",
            "--data", data_path,
            "--output", results_path,
            "--config", "configs/easy.yaml"
        ]
        
        if not run_command(track_cmd, f"Трекинг для gap_{gap}"):
            print(f"Пропуск оценки для gap_{gap} из-за ошибки трекинга")
            continue
        
        eval_cmd = [
            python_cmd, "-m", "src.evaluate",
            "--data", data_path,
            "--results", results_path
        ]
        
        if run_command(eval_cmd, f"Оценка для gap_{gap}"):
            success_count += 1

    print(f"Эксперимент завершен. Успешно обработано: {success_count}/{len(gaps)}")
    
    print("Запуск анализа результатов...")
    analyze_script = Path("analyze_gaps.py")
    analyze_cmd = [python_cmd, str(analyze_script)]
    run_command(analyze_cmd, "Анализ результатов")

if __name__ == "__main__":
    main()