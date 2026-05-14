"""
Точка входа приложения Liquid Glass UI.

Модуль инициализирует QApplication, создаёт главное окно с эффектом жидкого стекла
и запускает цикл обработки событий.
"""

import logging
import sys
from pathlib import Path

from PyQt6.QtWidgets import QApplication, QMainWindow
from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QPalette, QColor

from config import config
from glass_panel import GlassPanel

# Настройка логирования
logging.basicConfig(
    level=logging.DEBUG if config.debug_logging else logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout)
    ]
)

logger = logging.getLogger(__name__)


class GlassWindow(QMainWindow):
    """
    Главное окно приложения с эффектом жидкого стекла.
    
    Реализует:
    - Окно без рамок (frameless)
    - Прозрачный фон
    - Перетаскивание за любую область
    - Плавное появление/исчезновение
    """
    
    def __init__(self):
        """Инициализация главного окна."""
        super().__init__()
        
        self._setup_window()
        self._setup_glass_panel()
        self._apply_styles()
        
        logger.info("Окно GlassWindow инициализировано")
    
    def _setup_window(self) -> None:
        """
        Настройка основных параметров окна.
        
        Устанавливает размеры, флаги и прозрачность.
        """
        # Установка заголовка
        self.setWindowTitle(config.window.title)
        
        # Настройка флагов окна
        flags = Qt.WindowType.FramelessWindowHint  # Без рамок
        flags |= Qt.WindowType.Window  # Обычное окно
        flags |= Qt.WindowType.CustomizeWindowHint  # Кастомизация
        
        # Добавляем флаг для прозрачности на Windows
        if sys.platform == 'win32':
            flags |= Qt.WindowType.Tool  # Помогает с прозрачностью на Windows
        
        self.setWindowFlags(flags)
        
        # Включение прозрачности
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        
        # Установка размеров
        self.setMinimumSize(config.window.min_width, config.window.min_height)
        self.resize(config.window.width, config.window.height)
        
        # Центрирование окна на экране
        self._center_on_screen()
    
    def _center_on_screen(self) -> None:
        """Центрирование окна на текущем мониторе."""
        screen = self.screen().availableGeometry()
        window_rect = self.frameGeometry()
        
        # Вычисление центра
        center_point = screen.center() - window_rect.center()
        
        # Перемещение окна
        self.move(center_point)
        
        logger.debug(f"Окно центрировано на экране {screen}")
    
    def _setup_glass_panel(self) -> None:
        """
        Создание и настройка панели с эффектом стекла.
        
        GlassPanel занимает всё пространство окна.
        """
        self.glass_panel = GlassPanel(self)
        self.setCentralWidget(self.glass_panel)
        
        logger.debug("GlassPanel добавлен как центральный виджет")
    
    def _apply_styles(self) -> None:
        """Применение стилей к окну."""
        # Минимальные стили для прозрачности
        self.setStyleSheet("""
            QMainWindow {
                background-color: transparent;
            }
            GlassPanel {
                background-color: transparent;
            }
        """)
    
    def closeEvent(self, event):
        """
        Обработка события закрытия окна.
        
        Args:
            event: Событие закрытия
        """
        logger.info("Закрытие окна GlassWindow")
        
        # Здесь можно добавить fade-out анимацию перед закрытием
        event.accept()


def create_application() -> QApplication:
    """
    Создание и настройка экземпляра QApplication.
    
    Returns:
        Настроенный экземпляр QApplication
    """
    app = QApplication(sys.argv)
    
    # Настройка приложения
    app.setApplicationName("Liquid Glass UI")
    app.setOrganizationName("LiquidGlass")
    
    # Включение поддержки High DPI
    app.setHighDpiScaleFactorRoundingPolicy(
        Qt.HighDpiScaleFactorRoundingPolicy.PassThrough
    )
    
    logger.info("QApplication создан")
    
    return app


def check_opengl_support() -> bool:
    """
    Проверка доступности OpenGL.
    
    Returns:
        True если OpenGL доступен, False иначе
    """
    try:
        from OpenGL.GL import glGetString, GL_VERSION
        
        # Попытка получить версию OpenGL
        version = glGetString(GL_VERSION)
        
        if version:
            logger.info(f"OpenGL доступен: {version.decode('utf-8')}")
            return True
        else:
            logger.warning("OpenGL не вернул версию")
            return False
            
    except Exception as e:
        logger.error(f"OpenGL недоступен: {e}")
        return False


def main() -> int:
    """
    Точка входа приложения.
    
    Инициализирует приложение, создаёт окно и запускает цикл событий.
    
    Returns:
        Код выхода приложения
    """
    logger.info("=" * 50)
    logger.info("Запуск Liquid Glass UI")
    logger.info("=" * 50)
    
    # Проверка OpenGL
    if not check_opengl_support():
        if config.use_qpainter_fallback:
            logger.warning("OpenGL недоступен, но это не критично")
        else:
            logger.error("OpenGL обязателен для работы приложения")
            return 1
    
    # Создание приложения
    app = create_application()
    
    # Создание главного окна
    window = GlassWindow()
    window.show()
    
    logger.info(f"Окно показано: {config.window.width}x{config.window.height}")
    
    # Запуск цикла событий
    exit_code = app.exec()
    
    logger.info(f"Приложение завершено с кодом {exit_code}")
    
    return exit_code


if __name__ == "__main__":
    sys.exit(main())
