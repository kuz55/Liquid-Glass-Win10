# Liquid Glass UI

Прототип кастомного UI-фреймворка в стиле «жидкое стекло» для Windows 10 с поддержкой WSL2.

## Описание

Приложение демонстрирует эффект жидкого стекла с использованием GLSL шейдеров:
- **Динамическое размытие** фона с адаптивной интенсивностью
- **Эффект преломления** (refraction) с искажением
- **Полупрозрачность** с наложением шумовой текстуры
- **Спекулярные блики** по краям, реагирующие на позицию курсора
- **Анимация волны** при движении мыши внутри окна
- **Подсветка краёв** с настраиваемым цветом

## Структура проекта

```
liquid_glass/
├── main.py                    # Точка входа
├── glass_panel.py             # Виджет OpenGL с эффектом стекла
├── config.py                  # Конфигурация эффектов и производительности
├── shaders/
│   ├── vertex_shader.glsl     # Вершинный шейдер
│   └── fragment_shader.glsl   # Фрагментный шейдер с эффектами
├── utils/
│   ├── shader_program.py      # Управление шейдерными программами
│   └── noise_generator.py     # Генерация шумовых текстур
├── assets/                    # Директория для ассетов
├── requirements.txt           # Зависимости Python
├── README.md                  # Этот файл
└── .gitignore                 # Исключения Git
```

## Требования

- Python 3.10+
- PyQt6
- PyOpenGL
- numpy
- Pillow (опционально, для сохранения текстур)

## Установка

### На Windows (нативно)

1. Установите Python 3.10 или выше
2. Создайте виртуальное окружение:
   ```bash
   python -m venv venv
   ```
3. Активируйте окружение:
   ```bash
   # Windows CMD/PowerShell
   venv\Scripts\activate
   
   # Linux/macOS
   source venv/bin/activate
   ```
4. Установите зависимости:
   ```bash
   pip install -r requirements.txt
   ```
5. Запустите приложение:
   ```bash
   python main.py
   ```

### На WSL2 (Windows Subsystem for Linux)

Для работы графических приложений в WSL2 необходим X-сервер на стороне Windows.

#### Шаг 1: Установка VcXsrv (Windows)

1. Скачайте VcXsrv с [официальной страницы](https://sourceforge.net/projects/vcxsrv/)
2. Установите программу
3. Запустите **XLaunch** из меню Пуск
4. Выберите настройки:
   - **Multiple windows**
   - **Start no client**
   - ✓ **Disable access control** (важно!)
   - Finish

#### Шаг 2: Настройка WSL2

1. Откройте терминал WSL2
2. Добавьте переменную окружения DISPLAY:
   ```bash
   export DISPLAY=$(cat /etc/resolv.conf | grep nameserver | awk '{print $2}'):0
   ```
   
   Или добавьте в `~/.bashrc` для постоянного применения:
   ```bash
   echo 'export DISPLAY=$(cat /etc/resolv.conf | grep nameserver | awk '\''{print $2}'\''):0' >> ~/.bashrc
   source ~/.bashrc
   ```

3. Проверьте подключение:
   ```bash
   echo $DISPLAY
   # Должно вывести что-то вроде: 172.28.160.1:0
   ```

#### Шаг 3: Установка зависимостей в WSL2

```bash
# Обновление пакетов
sudo apt update && sudo apt upgrade -y

# Установка системных зависимостей
sudo apt install -y python3-pip python3-venv libgl1-mesa-glx libglu1-mesa

# Создание виртуального окружения
python3 -m venv venv
source venv/bin/activate

# Установка Python зависимостей
pip install -r requirements.txt
```

#### Шаг 4: Запуск приложения

```bash
source venv/bin/activate
python main.py
```

### Альтернатива: WSLg (Windows 11)

Если вы используете Windows 11 с WSLg, дополнительная настройка не требуется:

```bash
# Просто установите зависимости и запустите
pip install -r requirements.txt
python main.py
```

WSLg автоматически предоставляет поддержку графического интерфейса.

## Управление

| Клавиша | Действие |
|---------|----------|
| **F11** | Полноэкранный режим |
| **Esc** | Закрытие приложения |
| **ЛКМ + перетаскивание** | Перемещение окна |

## Настройка эффектов

Все параметры эффектов находятся в файле `config.py`. Основные настройки:

### EffectConfig

```python
blur_intensity: float = 3.5          # Интенсивность размытия (0.0 - 10.0)
refraction_strength: float = 0.15    # Сила преломления (0.0 - 1.0)
noise_level: float = 0.08            # Уровень шума (0.0 - 1.0)
specular_intensity: float = 0.8      # Интенсивность бликов (0.0 - 2.0)
cursor_influence_radius: float = 200 # Радиус влияния курсора (пиксели)
wave_amplitude: float = 0.02         # Амплитуда волны от курсора
base_alpha: float = 0.3              # Базовая прозрачность (0.0 - 1.0)
edge_color: Tuple[float, float, float] = (0.7, 0.85, 1.0)  # Цвет краёв RGB
edge_intensity: float = 0.6          # Интенсивность подсветки краёв
edge_width: float = 0.05             # Ширина края (% от размера)
```

### PerformanceConfig

```python
target_fps: int = 60                 # Целевой FPS
min_fps_threshold: int = 30          # Порог для упрощённого режима
adaptive_rendering: bool = True      # Включить адаптацию
```

## Устранение неполадок

### Проблема: Окно не отображается / чёрный экран

**Решение:**
1. Проверьте логи в консоли на наличие ошибок компиляции шейдеров
2. Убедитесь, что OpenGL доступен:
   ```bash
   glxinfo | grep "OpenGL version"
   ```
3. Для WSL2 убедитесь, что X-сервер запущен и `DISPLAY` установлен правильно

### Проблема: Ошибка "unable to open display"

**Решение для WSL2:**
1. Убедитесь, что VcXsrv запущен
2. Проверьте брандмауэр Windows — разрешите соединения для VcXsrv
3. Перезапустите XLaunch с опцией **Disable access control**
4. Обновите переменную DISPLAY:
   ```bash
   export DISPLAY=$(cat /etc/resolv.conf | grep nameserver | awk '{print $2}'):0
   ```

### Проблема: Низкая производительность

**Решение:**
1. Приложение автоматически переключается в упрощённый режим при низком FPS
2. Уменьшите параметры в `config.py`:
   - `blur_intensity`
   - `refraction_strength`
3. Уменьшите размер окна

### Проблема: Шейдеры не компилируются

**Решение:**
1. Проверьте версию OpenGL (требуется 3.3+):
   ```bash
   glxinfo | grep "OpenGL version"
   ```
2. Убедитесь, что файлы шейдеров существуют в директории `shaders/`
3. Проверьте логи — ошибки компиляции выводятся в консоль

### Проблема: Прозрачность не работает на Windows

**Решение:**
1. Убедитесь, что в `main.py` установлен флаг `Qt.WindowType.Tool`
2. Попробуйте запустить от имени администратора
3. Некоторые темы Windows могут блокировать прозрачность

## Расширение функциональности

### Добавление новых виджетов

GlassPanel может быть расширен для добавления UI элементов:

```python
from PyQt6.QtWidgets import QLabel, QPushButton

# В GlassWindow._setup_glass_panel():
label = QLabel("Привет!", self.glass_panel)
label.setStyleSheet("color: white; font-size: 24px;")
label.adjustSize()
```

### Кастомизация шейдеров

Измените `fragment_shader.glsl` для добавления новых эффектов:
- Градиенты
- Текстуры
- Пост-процессинг эффекты

## Лицензия

MIT License

## Авторы

Liquid Glass UI Project
