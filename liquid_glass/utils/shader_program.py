"""
Утилиты для работы с GLSL шейдерами.

Модуль предоставляет класс для компиляции, линковки и управления шейдерными программами.
"""

import logging
from pathlib import Path
from typing import Optional, Dict

from OpenGL.GL import (
    glCreateShader,
    glShaderSource,
    glCompileShader,
    glGetShaderiv,
    glGetShaderInfoLog,
    glCreateProgram,
    glAttachShader,
    glLinkProgram,
    glGetProgramiv,
    glGetProgramInfoLog,
    glDeleteShader,
    GL_VERTEX_SHADER,
    GL_FRAGMENT_SHADER,
    GL_COMPILE_STATUS,
    GL_LINK_STATUS,
)

logger = logging.getLogger(__name__)


class ShaderProgram:
    """
    Класс для управления GLSL шейдерной программой.
    
    Обрабатывает загрузку, компиляцию и линковку вершинных и фрагментных шейдеров.
    Предоставляет методы для получения локаций униформов и атрибутов.
    """
    
    def __init__(self, vertex_path: Path, fragment_path: Path):
        """
        Инициализация шейдерной программы.
        
        Args:
            vertex_path: Путь к файлу вершинного шейдера (.glsl)
            fragment_path: Путь к файлу фрагментного шейдера (.glsl)
        """
        self.vertex_path = vertex_path
        self.fragment_path = fragment_path
        
        self._program_id: Optional[int] = None
        self._vertex_shader_id: Optional[int] = None
        self._fragment_shader_id: Optional[int] = None
        
        self._uniform_locations: Dict[str, int] = {}
        self._attrib_locations: Dict[str, int] = {}
        
        self._compiled: bool = False
    
    def compile(self) -> bool:
        """
        Компиляция и линковка шейдерной программы.
        
        Returns:
            True если компиляция успешна, False в случае ошибки.
        """
        try:
            # Чтение исходного кода шейдеров
            vertex_source = self._read_shader_file(self.vertex_path)
            fragment_source = self._read_shader_file(self.fragment_path)
            
            if not vertex_source or not fragment_source:
                logger.error("Не удалось прочитать файлы шейдеров")
                return False
            
            # Создание и компиляция вершинного шейдера
            self._vertex_shader_id = glCreateShader(GL_VERTEX_SHADER)
            if not self._compile_shader(self._vertex_shader_id, vertex_source, "VERTEX"):
                return False
            
            # Создание и компиляция фрагментного шейдера
            self._fragment_shader_id = glCreateShader(GL_FRAGMENT_SHADER)
            if not self._compile_shader(self._fragment_shader_id, fragment_source, "FRAGMENT"):
                return False
            
            # Создание программы и прикрепление шейдеров
            self._program_id = glCreateProgram()
            glAttachShader(self._program_id, self._vertex_shader_id)
            glAttachShader(self._program_id, self._fragment_shader_id)
            
            # Линковка программы
            glLinkProgram(self._program_id)
            
            # Проверка статуса линковки
            link_status = glGetProgramiv(self._program_id, GL_LINK_STATUS)
            if not link_status:
                error_log = glGetProgramInfoLog(self._program_id).decode('utf-8')
                logger.error(f"Ошибка линковки шейдерной программы:\n{error_log}")
                self._cleanup_shaders()
                return False
            
            # Очистка временных объектов шейдеров после успешной линковки
            self._cleanup_shaders()
            
            self._compiled = True
            logger.info("Шейдерная программа успешно скомпилирована и залinkована")
            return True
            
        except Exception as e:
            logger.error(f"Критическая ошибка при компиляции шейдеров: {e}")
            self._cleanup_all()
            return False
    
    def _read_shader_file(self, path: Path) -> str:
        """
        Чтение содержимого файла шейдера.
        
        Args:
            path: Путь к файлу шейдера
            
        Returns:
            Исходный код шейдера или пустая строка при ошибке.
        """
        try:
            with open(path, 'r', encoding='utf-8') as f:
                return f.read()
        except FileNotFoundError:
            logger.error(f"Файл шейдера не найден: {path}")
            return ""
        except IOError as e:
            logger.error(f"Ошибка чтения файла шейдера {path}: {e}")
            return ""
    
    def _compile_shader(self, shader_id: int, source: str, shader_type: str) -> bool:
        """
        Компиляция отдельного шейдера.
        
        Args:
            shader_id: ID шейдера OpenGL
            source: Исходный код шейдера
            shader_type: Тип шейдера для логирования ("VERTEX" или "FRAGMENT")
            
        Returns:
            True если компиляция успешна.
        """
        glShaderSource(shader_id, source)
        glCompileShader(shader_id)
        
        # Проверка статуса компиляции
        compile_status = glGetShaderiv(shader_id, GL_COMPILE_STATUS)
        if not compile_status:
            error_log = glGetShaderInfoLog(shader_id).decode('utf-8')
            logger.error(f"Ошибка компиляции {shader_type} шейдера:\n{error_log}")
            glDeleteShader(shader_id)
            return False
        
        logger.info(f"{shader_type} шейдер успешно скомпилирован")
        return True
    
    def _cleanup_shaders(self) -> None:
        """Удаление объектов шейдеров после линковки программы."""
        if self._vertex_shader_id is not None:
            glDeleteShader(self._vertex_shader_id)
            self._vertex_shader_id = None
        
        if self._fragment_shader_id is not None:
            glDeleteShader(self._fragment_shader_id)
            self._fragment_shader_id = None
    
    def _cleanup_all(self) -> None:
        """Полная очистка всех ресурсов."""
        self._cleanup_shaders()
        if self._program_id is not None:
            from OpenGL.GL import glDeleteProgram
            glDeleteProgram(self._program_id)
            self._program_id = None
    
    @property
    def program_id(self) -> Optional[int]:
        """ID шейдерной программы OpenGL."""
        return self._program_id
    
    @property
    def is_compiled(self) -> bool:
        """Статус успешной компиляции программы."""
        return self._compiled
    
    def use(self) -> None:
        """Активация шейдерной программы для рендеринга."""
        if self._program_id is None:
            logger.warning("Попытка использовать нескомпилированную шейдерную программу")
            return
        
        from OpenGL.GL import glUseProgram
        glUseProgram(self._program_id)
    
    def unuse(self) -> None:
        """Деактивация шейдерной программы."""
        from OpenGL.GL import glUseProgram
        glUseProgram(0)
    
    def get_uniform_location(self, name: str) -> int:
        """
        Получение локации униформы по имени.
        
        Кэширует локации для повышения производительности.
        
        Args:
            name: Имя униформы в шейдере
            
        Returns:
            Локация униформы или -1 если не найдена.
        """
        if name not in self._uniform_locations:
            if self._program_id is None:
                return -1
            
            from OpenGL.GL import glGetUniformLocation
            self._uniform_locations[name] = glGetUniformLocation(self._program_id, name)
        
        return self._uniform_locations[name]
    
    def get_attrib_location(self, name: str) -> int:
        """
        Получение локации атрибута по имени.
        
        Кэширует локации для повышения производительности.
        
        Args:
            name: Имя атрибута в шейдере
            
        Returns:
            Локация атрибута или -1 если не найдена.
        """
        if name not in self._attrib_locations:
            if self._program_id is None:
                return -1
            
            from OpenGL.GL import glGetAttribLocation
            self._attrib_locations[name] = glGetAttribLocation(self._program_id, name)
        
        return self._attrib_locations[name]
    
    def set_uniform_1f(self, name: str, value: float) -> None:
        """Установка unifrom float значения."""
        if self._program_id is None:
            return
        
        from OpenGL.GL import glUniform1f
        loc = self.get_uniform_location(name)
        if loc >= 0:
            glUniform1f(loc, value)
    
    def set_uniform_2f(self, name: str, x: float, y: float) -> None:
        """Установка uniform vec2 значения."""
        if self._program_id is None:
            return
        
        from OpenGL.GL import glUniform2f
        loc = self.get_uniform_location(name)
        if loc >= 0:
            glUniform2f(loc, x, y)
    
    def set_uniform_3f(self, name: str, x: float, y: float, z: float) -> None:
        """Установка uniform vec3 значения."""
        if self._program_id is None:
            return
        
        from OpenGL.GL import glUniform3f
        loc = self.get_uniform_location(name)
        if loc >= 0:
            glUniform3f(loc, x, y, z)
    
    def set_uniform_1i(self, name: str, value: int) -> None:
        """Установка uniform int значения."""
        if self._program_id is None:
            return
        
        from OpenGL.GL import glUniform1i
        loc = self.get_uniform_location(name)
        if loc >= 0:
            glUniform1i(loc, value)
