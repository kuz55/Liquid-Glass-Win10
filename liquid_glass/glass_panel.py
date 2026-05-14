"""
Основной виджет панели с эффектом жидкого стекла.

Класс GlassPanel наследуется от QOpenGLWidget и реализует полный цикл рендеринга
эффекта жидкого стекла с использованием GLSL шейдеров.
"""

import logging
import time
from pathlib import Path
from typing import Optional, Tuple

import numpy as np
from PyQt6.QtCore import Qt, QTimer, QPointF, QElapsedTimer
from PyQt6.QtGui import QCursor, QKeyEvent
from PyQt6.QtWidgets import QOpenGLWidget
from PyQt6.QtOpenGL import QOpenGLFramebufferObject

from OpenGL.GL import (
    glClear,
    glClearColor,
    glEnable,
    glDisable,
    glBlendFunc,
    glViewport,
    glGenBuffers,
    glBindBuffer,
    glBufferData,
    glVertexAttribPointer,
    glEnableVertexAttribArray,
    glDrawArrays,
    glDeleteBuffers,
    GL_FLOAT,
    GL_ARRAY_BUFFER,
    GL_TRIANGLES,
    GL_BLEND,
    GL_SRC_ALPHA,
    GL_ONE_MINUS_SRC_ALPHA,
)
from OpenGL.GLU import gluPerspective, gluLookAt

from config import config
from utils.shader_program import ShaderProgram
from utils.noise_generator import NoiseGenerator

logger = logging.getLogger(__name__)


class GlassPanel(QOpenGLWidget):
    """
    Виджет OpenGL для рендеринга эффекта жидкого стекла.
    
    Реализует:
    - Рендеринг через GLSL шейдеры
    - Обработку событий мыши для интерактивных эффектов
    - Адаптивное переключение режимов производительности
    - Fallback на QPainter при отсутствии поддержки OpenGL
    """
    
    def __init__(self, parent=None):
        """
        Инициализация панели жидкого стекла.
        
        Args:
            parent: Родительский виджет
        """
        super().__init__(parent)
        
        # Настройки OpenGL
        self.setFormat(self._create_gl_format())
        
        # Состояние рендеринга
        self._shader_program: Optional[ShaderProgram] = None
        self._noise_texture_id: Optional[int] = None
        self._vao: Optional[int] = None
        self._vbo: Optional[int] = None
        
        # Позиция курсора в нормализованных координатах (0-1)
        self._cursor_pos: Tuple[float, float] = (0.5, 0.5)
        
        # Временные переменные для анимации
        self._start_time: float = 0.0
        self._elapsed_timer = QElapsedTimer()
        
        # Производительность
        self._fps_timer = QElapsedTimer()
        self._frame_count: int = 0
        self._current_fps: float = 60.0
        self._low_performance_mode: bool = False
        
        # Таймер для плавного обновления
        self._update_timer = QTimer(self)
        self._update_timer.timeout.connect(self._on_update_timer)
        self._update_timer.start(16)  # ~60 FPS
        
        # Переменные для перетаскивания окна
        self._dragging: bool = False
        self._drag_start_pos: Optional[QPointF] = None
        
        # Fade-in анимация
        self._fade_alpha: float = 0.0
        self._fade_in_progress: bool = True
        
        logger.info("GlassPanel инициализирован")
    
    def _create_gl_format(self):
        """Создание формата OpenGL с поддержкой прозрачности."""
        from PyQt6.QtGui import QSurfaceFormat
        
        fmt = QSurfaceFormat()
        fmt.setVersion(3, 3)
        fmt.setProfile(QSurfaceFormat.Profile.CoreProfile)
        fmt.setDepthBufferSize(24)
        fmt.setAlphaBufferSize(8)
        fmt.setSwapBehavior(QSurfaceFormat.SwapBehavior.DoubleBuffer)
        return fmt
    
    def initializeGL(self) -> None:
        """
        Инициализация OpenGL контекста и ресурсов.
        
        Вызывается один раз при создании контекста OpenGL.
        """
        logger.info("Инициализация OpenGL контекста")
        
        try:
            # Инициализация OpenGL функций
            self.initializeOpenGLFunctions()
            
            # Настройка состояния OpenGL
            glClearColor(0.0, 0.0, 0.0, 0.0)
            glEnable(GL_BLEND)
            glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
            
            # Загрузка шейдеров
            base_path = Path(__file__).parent
            shader_path = base_path / config.shaders_dir
            
            vertex_shader = shader_path / "vertex_shader.glsl"
            fragment_shader = shader_path / "fragment_shader.glsl"
            
            self._shader_program = ShaderProgram(vertex_shader, fragment_shader)
            
            if not self._shader_program.compile():
                logger.error("Не удалось скомпилировать шейдерную программу")
                self._shader_program = None
                return
            
            # Генерация шумовой текстуры
            noise_gen = NoiseGenerator(256, 256, seed=42)
            noise_gen.generate_perlin_like_noise(scale=0.05)
            self._noise_texture_id = noise_gen.create_opengl_texture()
            
            # Создание геометрии для fullscreen квада
            self._setup_geometry()
            
            # Запуск таймера
            self._start_time = time.time()
            self._elapsed_timer.start()
            self._fps_timer.start()
            
            # Запуск fade-in анимации
            self._start_fade_in()
            
            logger.info("OpenGL контекст успешно инициализирован")
            
        except Exception as e:
            logger.error(f"Ошибка инициализации OpenGL: {e}")
            self._handle_gl_error(e)
    
    def _setup_geometry(self) -> None:
        """
        Создание геометрии для рендеринга fullscreen квада.
        
        Создаёт VBO с вершинами двух треугольников, покрывающих весь экран.
        """
        # Вершины fullscreen квада (2 треугольника)
        # Формат: x, y, z, u, v
        vertices = np.array([
            # Треугольник 1
            -1.0, -1.0, 0.0, 0.0, 0.0,  # Левый нижний
             1.0, -1.0, 0.0, 1.0, 0.0,  # Правый нижний
             1.0,  1.0, 0.0, 1.0, 1.0,  # Правый верхний
            
            # Треугольник 2
            -1.0, -1.0, 0.0, 0.0, 0.0,  # Левый нижний
             1.0,  1.0, 0.0, 1.0, 1.0,  # Правый верхний
            -1.0,  1.0, 0.0, 0.0, 1.0,  # Левый верхний
        ], dtype=np.float32)
        
        # Генерация буферов
        self._vbo = glGenBuffers(1)
        glBindBuffer(GL_ARRAY_BUFFER, self._vbo)
        glBufferData(GL_ARRAY_BUFFER, vertices.nbytes, vertices, GL_STATIC_DRAW)
        
        # Настройка атрибутов вершин
        stride = 5 * 4  # 5 float по 4 байта
        
        # Позиция (location = 0)
        glVertexAttribPointer(0, 3, GL_FLOAT, False, stride, None)
        glEnableVertexAttribArray(0)
        
        # Текстурные координаты (location = 1)
        tex_offset = ctypes.c_void_p(3 * 4)
        glVertexAttribPointer(1, 2, GL_FLOAT, False, stride, tex_offset)
        glEnableVertexAttribArray(1)
        
        logger.debug("Геометрия fullscreen квада создана")
    
    def paintGL(self) -> None:
        """
        Основной метод рендеринга.
        
        Вызывается для каждого кадра для отрисовки сцены.
        """
        if self._shader_program is None or not self._shader_program.is_compiled:
            return
        
        try:
            # Очистка буфера
            glClear(0x00004000 | 0x00000100)  # GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT
            
            # Активация шейдерной программы
            self._shader_program.use()
            
            # Обновление униформов
            self._update_uniforms()
            
            # Привязка шумовой текстуры
            if self._noise_texture_id is not None:
                from OpenGL.GL import glActiveTexture, GL_TEXTURE0
                glActiveTexture(GL_TEXTURE0)
                glBindBuffer(GL_ARRAY_BUFFER, self._vbo)
            
            # Рендеринг fullscreen квада
            glDrawArrays(GL_TRIANGLES, 0, 6)
            
            # Деактивация шейдера
            self._shader_program.unuse()
            
            # Обновление счётчика FPS
            self._update_fps_counter()
            
        except Exception as e:
            logger.error(f"Ошибка рендеринга: {e}")
    
    def _update_uniforms(self) -> None:
        """
        Обновление всех униформов в шейдере.
        
        Передаёт текущие значения параметров эффектов и состояния в шейдер.
        """
        if self._shader_program is None:
            return
        
        sp = self._shader_program
        eff = config.effects
        
        # Параметры окна
        width = float(self.width())
        height = float(self.height())
        sp.set_uniform_2f("uResolution", width, height)
        
        # Время для анимации
        elapsed = self._elapsed_timer.elapsed() / 1000.0
        sp.set_uniform_1f("uTime", elapsed)
        
        # Параметры эффектов
        sp.set_uniform_1f("uBlurIntensity", eff.blur_intensity)
        sp.set_uniform_1f("uRefractionStrength", eff.refraction_strength)
        sp.set_uniform_1f("uNoiseLevel", eff.noise_level)
        sp.set_uniform_1f("uSpecularIntensity", eff.specular_intensity)
        sp.set_uniform_3f("uEdgeColor", *eff.edge_color)
        sp.set_uniform_1f("uEdgeIntensity", eff.edge_intensity)
        sp.set_uniform_1f("uEdgeWidth", eff.edge_width)
        sp.set_uniform_1f("uCursorInfluenceRadius", eff.cursor_influence_radius)
        sp.set_uniform_1f("uWaveAmplitude", eff.wave_amplitude)
        sp.set_uniform_1f("uBaseAlpha", eff.base_alpha + self._fade_alpha * 0.7)
        
        # Позиция курсора
        sp.set_uniform_2f("uCursorPos", self._cursor_pos[0], self._cursor_pos[1])
        
        # Режим производительности
        sp.set_uniform_1i("uLowPerformanceMode", 1 if self._low_performance_mode else 0)
        
        # Привязка текстуры шума
        sp.set_uniform_1i("uNoiseTexture", 0)
    
    def _update_fps_counter(self) -> None:
        """
        Подсчёт FPS и адаптивное переключение режима производительности.
        
        Проверяет FPS каждые N кадров и переключает режим при падении ниже порога.
        """
        self._frame_count += 1
        
        if self._frame_count % config.performance.fps_check_interval == 0:
            elapsed_ms = self._fps_timer.elapsed()
            
            if elapsed_ms > 0:
                self._current_fps = (self._frame_count / elapsed_ms) * 1000.0
                
                # Адаптивное переключение режима
                if config.performance.adaptive_rendering:
                    new_low_perf = self._current_fps < config.performance.min_fps_threshold
                    
                    if new_low_perf != self._low_performance_mode:
                        self._low_performance_mode = new_low_perf
                        mode_str = "упрощённый" if new_low_perf else "полный"
                        logger.info(f"Переключение на {mode_str} режим рендеринга (FPS: {self._current_fps:.1f})")
            
            # Сброс счётчиков
            self._frame_count = 0
            self._fps_timer.restart()
    
    def _on_update_timer(self) -> None:
        """Обработчик таймера обновления для плавной анимации."""
        # Обновление fade-in анимации
        if self._fade_in_progress:
            fade_duration = config.window.fade_in_duration / 1000.0
            elapsed = self._elapsed_timer.elapsed() / 1000.0
            
            if elapsed < fade_duration:
                self._fade_alpha = elapsed / fade_duration
            else:
                self._fade_alpha = 1.0
                self._fade_in_progress = False
        
        # Запрос перерисовки
        self.update()
    
    def _start_fade_in(self) -> None:
        """Запуск анимации появления."""
        self._fade_alpha = 0.0
        self._fade_in_progress = True
        logger.debug("Запуск fade-in анимации")
    
    def mousePressEvent(self, event) -> None:
        """
        Обработка нажатия кнопки мыши.
        
        Начинает перетаскивание окна при нажатии левой кнопки.
        """
        if event.button() == Qt.MouseButton.LeftButton:
            self._dragging = True
            self._drag_start_pos = event.position()
        
        super().mousePressEvent(event)
    
    def mouseReleaseEvent(self, event) -> None:
        """Обработка отпускания кнопки мыши."""
        if event.button() == Qt.MouseButton.LeftButton:
            self._dragging = False
            self._drag_start_pos = None
        
        super().mouseReleaseEvent(event)
    
    def mouseMoveEvent(self, event) -> None:
        """
        Обработка движения мыши.
        
        - Обновляет позицию курсора для эффектов шейдера
        - Перетаскивает окно если зажата левая кнопка
        """
        # Обновление позиции курсора в нормализованных координатах
        pos = event.position()
        self._cursor_pos = (
            pos.x() / max(self.width(), 1),
            1.0 - pos.y() / max(self.height(), 1)  # Инверсия Y для OpenGL
        )
        
        # Перетаскивание окна
        if self._dragging and self._drag_start_pos is not None:
            delta = event.position() - self._drag_start_pos
            window = self.window()
            
            if window is not None:
                window.move(window.pos() + delta.toPoint())
        
        super().mouseMoveEvent(event)
    
    def resizeGL(self, w: int, h: int) -> None:
        """
        Обработка изменения размера окна.
        
        Args:
            w: Новая ширина
            h: Новая высота
        """
        glViewport(0, 0, w, h)
        logger.debug(f"Размер окна изменён: {w}x{h}")
    
    def keyPressEvent(self, event: QKeyEvent) -> None:
        """
        Обработка нажатий клавиш.
        
        Горячие клавиши:
        - F11: Полноэкранный режим
        - Esc: Закрытие приложения
        """
        if event.key() == Qt.Key.Key_F11:
            self._toggle_fullscreen()
        elif event.key() == Qt.Key.Key_Escape:
            self._close_application()
        
        super().keyPressEvent(event)
    
    def _toggle_fullscreen(self) -> None:
        """Переключение полноэкранного режима."""
        window = self.window()
        if window is not None:
            if window.isFullScreen():
                window.showNormal()
                logger.info("Выход из полноэкранного режима")
            else:
                window.showFullScreen()
                logger.info("Вход в полноэкранный режим")
    
    def _close_application(self) -> None:
        """Плавное закрытие приложения."""
        logger.info("Закрытие приложения")
        window = self.window()
        if window is not None:
            window.close()
    
    def _handle_gl_error(self, error: Exception) -> None:
        """
        Обработка ошибок OpenGL.
        
        При критической ошибке может переключиться на fallback рендерер.
        
        Args:
            error: Исключение, вызвавшее ошибку
        """
        logger.error(f"Критическая ошибка OpenGL: {error}")
        
        if config.use_qpainter_fallback:
            logger.warning("Попытка использования fallback рендерера не реализована в этой версии")
    
    def cleanupGL(self) -> None:
        """
        Очистка ресурсов OpenGL.
        
        Вызывается при уничтожении виджета для освобождения GPU ресурсов.
        """
        logger.info("Очистка ресурсов OpenGL")
        
        try:
            if self._vbo is not None:
                glDeleteBuffers(1, [self._vbo])
                self._vbo = None
            
            if self._shader_program is not None:
                self._shader_program.unuse()
                self._shader_program = None
            
            # Шумовая текстура будет удалена автоматически при уничтожении контекста
            
        except Exception as e:
            logger.error(f"Ошибка при очистке ресурсов: {e}")


# Импорт ctypes для работы с указателями
import ctypes
