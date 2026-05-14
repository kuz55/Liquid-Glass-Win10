"""
Генератор шумовых текстур для эффекта жидкого стекла.

Модуль предоставляет функции для программной генерации 2D шума (Perlin-like)
и создания OpenGL текстур из сгенерированных данных.
"""

import logging
from pathlib import Path
from typing import Optional, Tuple

import numpy as np
from OpenGL.GL import (
    glGenTextures,
    glBindTexture,
    glTexImage2D,
    glTexParameteri,
    glGenerateMipmap,
    GL_TEXTURE_2D,
    GL_LINEAR,
    GL_REPEAT,
    GL_RGB,
    GL_UNSIGNED_BYTE,
)

logger = logging.getLogger(__name__)


class NoiseGenerator:
    """
    Генератор шумовых текстур для наложения на эффект стекла.
    
    Использует градиентный шум с интерполяцией для создания плавных переходов.
    Поддерживает генерацию текстур различных размеров и уровней детализации.
    """
    
    def __init__(self, width: int = 256, height: int = 256, seed: Optional[int] = None):
        """
        Инициализация генератора шума.
        
        Args:
            width: Ширина генерируемой текстуры
            height: Высота генерируемой текстуры
            seed: Seed для воспроизводимости (None для случайного)
        """
        self.width = width
        self.height = height
        self.seed = seed
        
        if seed is not None:
            np.random.seed(seed)
        
        self._texture_id: Optional[int] = None
        self._noise_data: Optional[np.ndarray] = None
    
    def generate_value_noise(self, octaves: int = 3) -> np.ndarray:
        """
        Генерация значениевого шума с несколькими октавами.
        
        Args:
            octaves: Количество октав для детализации
            
        Returns:
            NumPy массив размером (height, width, 3) с RGB данными шума
        """
        logger.info(f"Генерация значениевого шума {self.width}x{self.height}, октавы: {octaves}")
        
        # Базовая сетка случайных значений
        noise = np.zeros((self.height, self.width, 3), dtype=np.float32)
        
        for octave in range(octaves):
            # Частота и амплитуда для текущей октавы
            freq = 2 ** octave
            amp = 1.0 / (octave + 1)
            
            # Генерация случайных значений для контрольных точек
            grid_h = self.height // (freq * 4) + 1
            grid_w = self.width // (freq * 4) + 1
            
            random_grid = np.random.rand(grid_h, grid_w, 3).astype(np.float32)
            
            # Интерполяция между контрольными точками
            for y in range(self.height):
                for x in range(self.width):
                    # Нормализованные координаты в сетке
                    gx = (x / freq) % (grid_w - 1)
                    gy = (y / freq) % (grid_h - 1)
                    
                    ix0 = int(gx)
                    iy0 = int(gy)
                    ix1 = min(ix0 + 1, grid_w - 1)
                    iy1 = min(iy0 + 1, grid_h - 1)
                    
                    # Коэффициенты интерполяции
                    fx = gx - ix0
                    fy = gy - iy0
                    
                    # Билинейная интерполяция
                    v00 = random_grid[iy0, ix0]
                    v10 = random_grid[iy0, ix1]
                    v01 = random_grid[iy1, ix0]
                    v11 = random_grid[iy1, ix1]
                    
                    # Плавная интерполяция (smoothstep)
                    sx = fx * fx * (3 - 2 * fx)
                    sy = fy * fy * (3 - 2 * fy)
                    
                    nx0 = v00 * (1 - sx) + v10 * sx
                    nx1 = v01 * (1 - sx) + v11 * sx
                    nx = nx0 * (1 - sy) + nx1 * sy
                    
                    noise[y, x] += nx * amp
        
        # Нормализация к диапазону [0, 1]
        noise = np.clip(noise, 0.0, 1.0)
        
        # Конвертация в uint8 для OpenGL
        self._noise_data = (noise * 255).astype(np.uint8)
        
        return self._noise_data
    
    def generate_perlin_like_noise(self, scale: float = 0.05) -> np.ndarray:
        """
        Генерация шума в стиле Perlin с использованием синусоидальных функций.
        
        Этот метод быстрее классического Perlin и даёт визуально приятный результат.
        
        Args:
            scale: Масштаб шума (меньше = более крупные паттерны)
            
        Returns:
            NumPy массив размером (height, width, 3) с RGB данными
        """
        logger.info(f"Генерация Perlin-like шума {self.width}x{self.height}, масштаб: {scale}")
        
        # Создание координатных сеток
        y_coords, x_coords = np.mgrid[0:self.height, 0:self.width]
        
        # Нормализация координат
        x_norm = x_coords.astype(np.float32) * scale
        y_norm = y_coords.astype(np.float32) * scale
        
        # Генерация нескольких слоёв шума с разными частотами
        noise_r = np.zeros((self.height, self.width), dtype=np.float32)
        noise_g = np.zeros((self.height, self.width), dtype=np.float32)
        noise_b = np.zeros((self.height, self.width), dtype=np.float32)
        
        # Случайные фазы для каждого канала
        phase_r = np.random.rand() * 2 * np.pi
        phase_g = np.random.rand() * 2 * np.pi
        phase_b = np.random.rand() * 2 * np.pi
        
        for i in range(4):
            freq = 1.0 + i * 0.5
            amp = 1.0 / (i + 1)
            
            # Добавление синусоидальных волн под разными углами
            angle1 = np.random.rand() * 2 * np.pi
            angle2 = np.random.rand() * 2 * np.pi
            
            noise_r += np.sin(x_norm * freq * np.cos(angle1) + y_norm * freq * np.sin(angle1) + phase_r) * amp
            noise_r += np.sin(x_norm * freq * np.cos(angle2) + y_norm * freq * np.sin(angle2) + phase_r) * amp
            
            noise_g += np.sin(x_norm * freq * np.cos(angle1 + 1) + y_norm * freq * np.sin(angle1 + 1) + phase_g) * amp
            noise_g += np.sin(x_norm * freq * np.cos(angle2 + 1) + y_norm * freq * np.sin(angle2 + 1) + phase_g) * amp
            
            noise_b += np.sin(x_norm * freq * np.cos(angle1 + 2) + y_norm * freq * np.sin(angle1 + 2) + phase_b) * amp
            noise_b += np.sin(x_norm * freq * np.cos(angle2 + 2) + y_norm * freq * np.sin(angle2 + 2) + phase_b) * amp
        
        # Нормализация каждого канала к [0, 1]
        noise_r = (noise_r - noise_r.min()) / (noise_r.max() - noise_r.min() + 1e-6)
        noise_g = (noise_g - noise_g.min()) / (noise_g.max() - noise_g.min() + 1e-6)
        noise_b = (noise_b - noise_b.min()) / (noise_b.max() - noise_b.min() + 1e-6)
        
        # Объединение в RGB массив
        noise = np.stack([noise_r, noise_g, noise_b], axis=-1)
        
        # Конвертация в uint8
        self._noise_data = (noise * 255).astype(np.uint8)
        
        return self._noise_data
    
    def create_opengl_texture(self, noise_data: Optional[np.ndarray] = None) -> int:
        """
        Создание OpenGL текстуры из шумовых данных.
        
        Args:
            noise_data: NumPy массив с данными шума (если None, используется сгенерированный)
            
        Returns:
            ID созданной OpenGL текстуры
        """
        if noise_data is None:
            noise_data = self._noise_data
        
        if noise_data is None:
            logger.error("Попытка создать текстуру без данных шума")
            raise ValueError("Шумовые данные не сгенерированы")
        
        # Генерация ID текстуры
        texture_id = glGenTextures(1)
        glBindTexture(GL_TEXTURE_2D, texture_id)
        
        # Установка параметров текстуры
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, GL_REPEAT)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, GL_REPEAT)
        
        # Загрузка данных в текстуру
        glTexImage2D(
            GL_TEXTURE_2D,
            0,
            GL_RGB,
            self.width,
            self.height,
            0,
            GL_RGB,
            GL_UNSIGNED_BYTE,
            noise_data
        )
        
        # Генерация мипмапов для лучшего качества при уменьшении
        glGenerateMipmap(GL_TEXTURE_2D)
        
        self._texture_id = texture_id
        logger.info(f"Создана OpenGL текстура шума ID={texture_id}")
        
        return texture_id
    
    @property
    def texture_id(self) -> Optional[int]:
        """ID созданной OpenGL текстуры."""
        return self._texture_id
    
    @property
    def noise_data(self) -> Optional[np.ndarray]:
        """NumPy массив с данными шума."""
        return self._noise_data
    
    def save_to_png(self, filepath: Path) -> None:
        """
        Сохранение шумовой текстуры в PNG файл.
        
        Args:
            filepath: Путь для сохранения файла
        """
        if self._noise_data is None:
            logger.error("Попытка сохранить несгенерированный шум")
            return
        
        try:
            from PIL import Image
            
            img = Image.fromarray(self._noise_data, mode='RGB')
            img.save(filepath, 'PNG')
            logger.info(f"Шумовая текстура сохранена в {filepath}")
        except ImportError:
            logger.warning("PIL/Pillow не установлен, невозможно сохранить PNG")
        except Exception as e:
            logger.error(f"Ошибка при сохранении PNG: {e}")


def create_noise_texture(
    width: int = 256,
    height: int = 256,
    noise_type: str = "perlin",
    seed: Optional[int] = None
) -> Tuple[int, np.ndarray]:
    """
    Удобная функция для быстрого создания шумовой текстуры.
    
    Args:
        width: Ширина текстуры
        height: Высота текстуры
        noise_type: Тип шума ("value" или "perlin")
        seed: Seed для воспроизводимости
        
    Returns:
        Кортеж (texture_id, noise_data)
    """
    generator = NoiseGenerator(width, height, seed)
    
    if noise_type == "value":
        noise_data = generator.generate_value_noise()
    else:
        noise_data = generator.generate_perlin_like_noise()
    
    texture_id = generator.create_opengl_texture()
    
    return texture_id, noise_data
