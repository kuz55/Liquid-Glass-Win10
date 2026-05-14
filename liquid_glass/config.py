"""
Конфигурация приложения Liquid Glass UI.

Все настраиваемые параметры эффектов и производительности вынесены в этот модуль.
"""

from dataclasses import dataclass, field
from typing import Tuple


@dataclass
class EffectConfig:
    """Настройки визуальных эффектов жидкого стекла."""
    
    # Интенсивность размытия фона (0.0 - 10.0)
    blur_intensity: float = 3.5
    
    # Сила преломления (искажение фона) (0.0 - 1.0)
    refraction_strength: float = 0.15
    
    # Уровень шума (прозрачность шумовой текстуры) (0.0 - 1.0)
    noise_level: float = 0.08
    
    # Интенсивность спекулярных бликов (0.0 - 2.0)
    specular_intensity: float = 0.8
    
    # Радиус влияния курсора для бликов (в пикселях)
    cursor_influence_radius: float = 200.0
    
    # Скорость затухания анимации волны (0.0 - 1.0)
    wave_decay: float = 0.95
    
    # Амплитуда волны от курсора
    wave_amplitude: float = 0.02
    
    # Базовая прозрачность стекла (0.0 - 1.0)
    base_alpha: float = 0.3
    
    # Цвет подсветки краёв (RGB, 0.0 - 1.0)
    edge_color: Tuple[float, float, float] = field(default=(0.7, 0.85, 1.0))
    
    # Интенсивность подсветки краёв (0.0 - 1.0)
    edge_intensity: float = 0.6
    
    # Ширина края для подсветки (в % от размера)
    edge_width: float = 0.05


@dataclass
class PerformanceConfig:
    """Настройки производительности и рендеринга."""
    
    # Целевой FPS для адаптивного рендеринга
    target_fps: int = 60
    
    # Минимальный FPS перед переключением на упрощённый режим
    min_fps_threshold: int = 30
    
    # Интервал между проверками FPS (в кадрах)
    fps_check_interval: int = 30
    
    # Включить ли адаптивный рендеринг
    adaptive_rendering: bool = True
    
    # Максимальное время рендера кадра (мс) для адаптации
    max_frame_time_ms: float = 33.0
    
    # Упрощать ли шум в режиме низкой производительности
    simplify_noise: bool = True
    
    # Уменьшать ли качество блюра при низкой производительности
    reduce_blur_quality: bool = True


@dataclass
class WindowConfig:
    """Настройки окна приложения."""
    
    # Начальная ширина окна
    width: int = 800
    
    # Начальная высота окна
    height: int = 600
    
    # Минимальная ширина
    min_width: int = 400
    
    # Минимальная высота
    min_height: int = 300
    
    # Заголовок окна
    title: str = "Liquid Glass UI"
    
    # Включить полноэкранный режим по умолчанию
    fullscreen_default: bool = False
    
    # Время fade-in анимации при запуске (мс)
    fade_in_duration: int = 500
    
    # Время fade-out анимации при закрытии (мс)
    fade_out_duration: int = 300


@dataclass
class Config:
    """Основной класс конфигурации, объединяющий все настройки."""
    
    effects: EffectConfig = field(default_factory=EffectConfig)
    performance: PerformanceConfig = field(default_factory=PerformanceConfig)
    window: WindowConfig = field(default_factory=WindowConfig)
    
    # Путь к директории с ассетами (относительно корня проекта)
    assets_dir: str = "assets"
    
    # Путь к директории с шейдерами
    shaders_dir: str = "shaders"
    
    # Включить логирование отладочной информации
    debug_logging: bool = True
    
    # Использовать fallback рендер через QPainter если OpenGL недоступен
    use_qpainter_fallback: bool = True


# Глобальный экземпляр конфигурации
config = Config()
