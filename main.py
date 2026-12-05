import logging
import os
import random

LOGGER = logging.getLogger("fitness_game")
ROUNDS = 3
MAX_POINTS = 10
LOG_LEVELS = ("DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL")


def configure_logging() -> None:
    level = os.getenv("LOG_LEVEL", "INFO").strip().upper()
    if level not in LOG_LEVELS:
        raise SystemExit(f"LOG_LEVEL должен быть одним из: {', '.join(LOG_LEVELS)}")
    logging.basicConfig(
        level=level,
        format="%(asctime)s | %(levelname)-8s | %(message)s",
        handlers=[
            logging.StreamHandler(),
            logging.FileHandler("fitness-game.log", encoding="utf-8"),
        ],
    )


def play() -> int:
    score = 0
    LOGGER.info("Игра началась. Всего раундов: %d.", ROUNDS)
    print("Точность подхода")
    print(
        "В каждом раунде запомни цель, нажми Enter и введи количество повторений по памяти."
    )

    for round_number in range(1, ROUNDS + 1):
        target = random.randint(8, 24)
        LOGGER.debug("Цель раунда %d: %d повторений.", round_number, target)
        input(
            f"Раунд {round_number}/{ROUNDS}. Цель: {target}. Нажми Enter, чтобы продолжить."
        )
        print("\n" * 24)
        while True:
            answer = input("Сколько повторений было в задании? ")
            try:
                repetitions = int(answer)
            except ValueError:
                LOGGER.error("Ответ не удалось прочитать как целое число.")
                print("Введи целое число.")
                continue
            if not 1 <= repetitions <= 100:
                LOGGER.warning("Число повторений должно быть от 1 до 100.")
                print("Допустимый диапазон: 1–100.")
                continue
            break

        error = abs(target - repetitions)
        points = max(0, MAX_POINTS - error)
        score += points
        LOGGER.info("Раунд %d завершён. Начислено очков: %d.", round_number, points)
        print(f"Цель: {target}. Твой ответ: {repetitions}. Очки: {points}.")

    LOGGER.info("Игра завершена. Итоговый счёт: %d.", score)
    print(f"Итог: {score} из {ROUNDS * MAX_POINTS}.")
    return score


def main() -> int:
    configure_logging()
    try:
        play()
    except EOFError:
        LOGGER.critical("Поток ввода закрылся до окончания игры. Результат недоступен.")
        return 1
    except KeyboardInterrupt:
        LOGGER.info("Пользователь остановил игру.")
        return 130
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
