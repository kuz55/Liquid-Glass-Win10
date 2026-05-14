#version 330 core

// Входящие данные от вершинного шейдера
in vec2 vTexCoord;        // Текстурные координаты
in vec3 vPosition;        // Позиция вершины
in vec2 vScreenCoord;     // Нормализованные экранные координаты

// Выходной цвет фрагмента
out vec4 FragColor;

// ============================================================================
// УНИФОРМЫ - НАСТРОЙКИ ЭФФЕКТОВ
// ============================================================================

// Параметры размытия фона
uniform float uBlurIntensity;       // Интенсивность гауссовского размытия
uniform float uRefractionStrength;  // Сила преломления (искажение фона)

// Параметры шума
uniform float uNoiseLevel;          // Уровень наложения шума
uniform sampler2D uNoiseTexture;    // Текстура шума

// Параметры бликов и подсветки
uniform float uSpecularIntensity;   // Интенсивность спекулярных бликов
uniform vec3 uEdgeColor;            // Цвет подсветки краёв
uniform float uEdgeIntensity;       // Интенсивность подсветки краёв
uniform float uEdgeWidth;           // Ширина края для подсветки

// Параметры курсора
uniform vec2 uCursorPos;            // Позиция курсора в экранных координатах (0-1)
uniform float uCursorInfluenceRadius; // Радиус влияния курсора
uniform float uWaveAmplitude;       // Амплитуда волны от курсора
uniform float uTime;                // Время для анимации

// Параметры окна
uniform vec2 uResolution;           // Разрешение окна (ширина, высота)
uniform float uBaseAlpha;           // Базовая прозрачность стекла

// Режим производительности
uniform int uLowPerformanceMode;    // Флаг упрощённого рендеринга

// ============================================================================
// ВСПОМОГАТЕЛЬНЫЕ ФУНКЦИИ
// ============================================================================

// Псевдослучайная функция для шума
float random(vec2 st) {
    return fract(sin(dot(st.xy, vec2(12.9898, 78.233))) * 43758.5453123);
}

// 2D шум значения
float noise(vec2 st) {
    vec2 i = floor(st);
    vec2 f = fract(st);
    
    // Четыре угла в текстовых координатах
    float a = random(i);
    float b = random(i + vec2(1.0, 0.0));
    float c = random(i + vec2(0.0, 1.0));
    float d = random(i + vec2(1.0, 1.0));
    
    // Кубическая интерполяция (Hermite)
    vec2 u = f * f * (3.0 - 2.0 * f);
    
    return mix(a, b, u.x) + (c - a) * u.y * (1.0 - u.x) + (d - b) * u.x * u.y;
}

// Функция плавного шага (smoothstep)
float smoothStep(float edge0, float edge1, float x) {
    float t = clamp((x - edge0) / (edge1 - edge0), 0.0, 1.0);
    return t * t * (3.0 - 2.0 * t);
}

// Расчёт расстояния до края для подсветки
float edgeDistance(vec2 uv, vec2 resolution) {
    vec2 dist = min(uv, 1.0 - uv);
    return min(dist.x * resolution.x, dist.y * resolution.y);
}

// ============================================================================
// ОСНОВНАЯ ФУНКЦИЯ ФРАГМЕНТНОГО ШЕЙДЕРА
// ============================================================================

void main() {
    // Нормализованные текстурные координаты (0-1)
    vec2 uv = vTexCoord;
    
    // ========================================================================
    // 1. ЭФФЕКТ ПРЕЛОМЛЕНИЯ (REFRACTION)
    // ========================================================================
    
    // Искажение координат на основе шума для эффекта преломления
    vec2 refractOffset = vec2(0.0);
    
    if (uLowPerformanceMode == 0) {
        // Полноценное преломление с использованием шума
        float noiseVal = texture(uNoiseTexture, uv * 4.0).r;
        refractOffset = (noiseVal - 0.5) * uRefractionStrength;
        
        // Добавление динамической составляющей от времени
        float timeNoise = noise(uv * 10.0 + uTime * 0.1);
        refractOffset += (timeNoise - 0.5) * uRefractionStrength * 0.3;
    } else {
        // Упрощённое преломление для низкого FPS
        refractOffset = (uv - 0.5) * uRefractionStrength * 0.3;
    }
    
    vec2 refractUV = uv + refractOffset;
    refractUV = clamp(refractUV, 0.0, 1.0);
    
    // ========================================================================
    // 2. ДИНАМИЧЕСКОЕ РАЗМЫТИЕ (BLUR)
    // ========================================================================
    
    // Базовый цвет с учётом преломления
    vec3 baseColor = vec3(0.85, 0.9, 0.95); // Светло-голубой оттенок стекла
    
    // Применение размытия через суммирование соседних пикселей
    if (uLowPerformanceMode == 0 && uBlurIntensity > 0.0) {
        float blurSize = uBlurIntensity / uResolution.y;
        
        vec3 blurSum = vec3(0.0);
        float weightSum = 0.0;
        
        // Простое гауссовское размытие (5x5 ядро)
        for (int x = -2; x <= 2; x++) {
            for (int y = -2; y <= 2; y++) {
                vec2 offset = vec2(x, y) * blurSize;
                float weight = exp(-float(x*x + y*y) / 8.0);
                
                vec3 sampleColor = baseColor;
                if (uLowPerformanceMode == 0) {
                    sampleColor = texture(uNoiseTexture, refractUV + offset).rgb * 0.1 + baseColor * 0.9;
                }
                
                blurSum += sampleColor * weight;
                weightSum += weight;
            }
        }
        
        baseColor = blurSum / weightSum;
    }
    
    // ========================================================================
    // 3. НАЛОЖЕНИЕ ШУМА (NOISE OVERLAY)
    // ========================================================================
    
    float noiseValue = 0.0;
    
    if (uLowPerformanceMode == 0 || uNoiseLevel > 0.0) {
        // Получение значения шума из текстуры
        vec3 noiseColor = texture(uNoiseTexture, uv * 8.0).rgb;
        noiseValue = (noiseColor.r + noiseColor.g + noiseColor.b) / 3.0;
        
        // Добавление процедурного шума для детализации
        float procNoise = noise(uv * 50.0 + uTime * 0.5);
        noiseValue = mix(noiseValue, procNoise, 0.3);
        
        // Наложение шума на базовый цвет
        baseColor = mix(baseColor, baseColor + noiseValue * 0.1, uNoiseLevel);
    }
    
    // ========================================================================
    // 4. СПЕКУЛЯРНЫЕ БЛИКИ ОТ КУРСОРА
    // ========================================================================
    
    float specularHighlight = 0.0;
    
    // Расчёт расстояния от текущего фрагмента до курсора
    vec2 cursorDir = uv - uCursorPos;
    float cursorDist = length(cursorDir);
    
    // Нормализация радиуса влияния к координатам текстуры
    float normalizedRadius = uCursorInfluenceRadius / min(uResolution.x, uResolution.y);
    
    if (cursorDist < normalizedRadius) {
        // Вычисление интенсивности блика на основе расстояния до курсора
        float falloff = 1.0 - smoothStep(0.0, normalizedRadius, cursorDist);
        
        // Направление к курсору для расчёта угла отражения
        vec3 lightDir = normalize(vec3(cursorDir, 0.5));
        vec3 viewDir = vec3(0.0, 0.0, 1.0);
        vec3 reflectDir = reflect(-lightDir, vec3(0.0, 0.0, 1.0));
        
        // Спекулярный компонент (модель Фонга)
        float specAngle = max(dot(reflectDir, viewDir), 0.0);
        specularHighlight = pow(specAngle, 32.0) * falloff * uSpecularIntensity;
    }
    
    // ========================================================================
    // 5. АНИМАЦИЯ ВОЛНЫ ОТ КУРСОРА
    // ========================================================================
    
    float waveEffect = 0.0;
    
    if (uLowPerformanceMode == 0 && uWaveAmplitude > 0.0) {
        // Создание расходящихся волн от позиции курсора
        float waveDist = length(cursorDir);
        float wavePhase = waveDist * 50.0 - uTime * 5.0;
        
        // Затухание волны с расстоянием
        float waveDecay = exp(-waveDist * 10.0);
        
        waveEffect = sin(wavePhase) * uWaveAmplitude * waveDecay;
        baseColor += waveEffect;
    }
    
    // ========================================================================
    // 6. ПОДСВЕТКА КРАЁВ (EDGE GLOW)
    // ========================================================================
    
    float edgeDist = edgeDistance(uv, uResolution);
    float edgeFactor = smoothStep(0.0, uEdgeWidth * min(uResolution.x, uResolution.y), edgeDist);
    edgeFactor = 1.0 - edgeFactor;
    
    vec3 edgeGlow = uEdgeColor * edgeFactor * uEdgeIntensity;
    
    // ========================================================================
    // 7. ФИНАЛЬНАЯ КОМПОЗИЦИЯ
    // ========================================================================
    
    // Объединение всех компонентов
    vec3 finalColor = baseColor;
    finalColor += specularHighlight;
    finalColor += edgeGlow;
    
    // Применение базовой прозрачности
    float alpha = uBaseAlpha;
    
    // Усиление альфа-канала в области бликов и краёв
    alpha += specularHighlight * 0.3;
    alpha += edgeFactor * uEdgeIntensity * 0.2;
    alpha = clamp(alpha, uBaseAlpha, 1.0);
    
    // В режиме низкой производительности уменьшаем сложность
    if (uLowPerformanceMode == 1) {
        finalColor = baseColor + edgeGlow * 0.5;
        alpha = uBaseAlpha;
    }
    
    // Итоговый цвет фрагмента
    FragColor = vec4(finalColor, alpha);
}
