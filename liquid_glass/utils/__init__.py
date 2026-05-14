# Utils package for Liquid Glass UI

"""
Утилиты для проекта Liquid Glass UI.

Этот пакет содержит вспомогательные модули:
- shader_program: Управление GLSL шейдерами
- noise_generator: Генерация шумовых текстур
"""

from .shader_program import ShaderProgram
from .noise_generator import NoiseGenerator, create_noise_texture

__all__ = [
    'ShaderProgram',
    'NoiseGenerator',
    'create_noise_texture',
]
