#version 330 core

// Входные атрибуты вершин
layout(location = 0) in vec3 aPosition;    // Позиция вершины (x, y, z)
layout(location = 1) in vec2 aTexCoord;    // Текстурные координаты (u, v)

// Выходящие данные для фрагментного шейдера
out vec2 vTexCoord;       // Текстурные координаты
out vec3 vPosition;       // Позиция в пространстве экрана
out vec2 vScreenCoord;    // Нормализованные экранные координаты (-1 до 1)

// Униформы для трансформации
uniform mat4 uModelMatrix;      // Модельная матрица
uniform mat4 uViewMatrix;       // Матрица вида
uniform mat4 uProjectionMatrix; // Проекционная матрица

void main() {
    // Передача текстурных координат во фрагментный шейдер
    vTexCoord = aTexCoord;
    
    // Сохранение позиции для расчётов
    vPosition = aPosition;
    
    // Вычисление экранных координат для эффектов
    vec4 clipPos = uProjectionMatrix * uViewMatrix * uModelMatrix * vec4(aPosition, 1.0);
    gl_Position = clipPos;
    
    // Нормализованные координаты экрана (для эффектов зависящих от позиции)
    vScreenCoord = clipPos.xy / clipPos.w;
}
