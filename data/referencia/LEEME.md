# Población (opcional)

Para que el mapa nacional y la tabla puedan mostrar **tasas por 100 mil habitantes**, agregar aquí
el archivo `poblacion_departamento.csv` con tres columnas:

```
ano,cod_dep,poblacion
2024,01,431000
2024,02,1190000
```

- `ano`: año.
- `cod_dep`: código INEI del departamento, con dos dígitos (01 Amazonas … 25 Ucayali).
- `poblacion`: habitantes estimados para ese año.

Fuente sugerida: estimaciones y proyecciones de población del INEI. Los valores del ejemplo son
ilustrativos; no deben usarse. Sin este archivo el tablero funciona igual y muestra solo casos.
