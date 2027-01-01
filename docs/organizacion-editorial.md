# Organización editorial del proyecto

MGP se organiza por evaluaciones. El Tablero PAES reúne M1 y M2 y enlaza las preguntas con contenidos escolares, habilidades y objetivos del currículo chileno.

## Capítulos y colecciones

Los 14 capítulos escolares se ordenan en `_capitulos.yml`. Cada capítulo reúne secciones, subsecciones y objetos de conocimiento. Los identificadores permanentes se conservan cuando cambia la numeración.

Las pruebas son colecciones de preguntas. Se mantiene la numeración original incluso si el cuadernillo contiene una selección. Los índices y las colecciones tienen navegación propia.

## Procedencia

Los objetos originales se identifican como tales. Todo material externo debe declarar autor, título, fuente, enlace, año, titular de derechos, alcance de la transcripción y fundamento de uso.

## Enunciados, explicación y ejemplos

La presentación sigue la separación que muestran las páginas de Johnston (2021),
*Introduction to Linear and Matrix Algebra*, aportadas como referencia visual:
el enunciado se delimita, la explicación se desarrolla en el texto y el ejemplo
constituye un entorno independiente. No se copian sus enunciados ni sus ejemplos.

- **plain**, barra naranjo: teoremas, propiedades, proposiciones, leyes, principios,
  lemas, corolarios, axiomas y conjeturas. El entorno incluye hipótesis y conclusión.
- **definition**, barra azul: definiciones. Los términos definidos se destacan en
  negrita. Si se introducen varios términos relacionados, se usa una lista de incisos alfabéticos.
- **remark**, barra verde: ejemplos y observaciones matemáticas delimitadas.
  La solución forma parte del ejemplo. Varios casos se enumeran juntos cuando
  comparten una estructura o un objetivo; los ejemplos independientes se separan.

Las explicaciones, motivaciones, consejos docentes, técnicas y aplicaciones se
escriben como prosa normal, sin presentarlos automáticamente como definiciones u
observaciones. Una demostración, cuando exista, se escribe fuera del enunciado.
Las condiciones que determinan el significado o la validez de un enunciado se
conservan dentro de él.

El contenedor `.knowledge-object` conserva el tag, los enlaces y las relaciones,
pero no lleva barra. Los hijos `#def-TAG`, `#prp-TAG`, `#thm-TAG` y `#exm-TAG`
llevan, respectivamente, `.theorem-style-definition`, `.theorem-style-plain`,
`.theorem-style-plain` y `.theorem-style-remark`. Los objetos expositivos usan
`#concept-TAG .editorial-text`, sin numeración de definición. Los tags publicados
se conservan; las antiguas anclas `def-TAG` de objetos expositivos se mantienen
como anclas de compatibilidad, sin crear un entorno de definición.

Las listas de QMD se convierten en listas HTML. Los colores se definen en `styles.css`. El registro valida la separación
entre entornos y rechaza un ejemplo contenido dentro de un enunciado.

## Marcadores de listas

Se usan `(a), (b), (c)` para los incisos de enunciados, definiciones y ejemplos,
con el mismo criterio en las familias plain, definition y remark. Las propiedades
independientes se separan en incisos; las hipótesis comunes van antes de la lista
y las restricciones particulares permanecen junto a la afirmación correspondiente.
Una cadena de igualdades que desarrolla una sola expresión no se divide
artificialmente en propiedades distintas.

Los pasos de un procedimiento o de una solución usan `1., 2., 3.`. La numeración
del entorno y la de sus incisos son independientes: «Proposición 1, inciso (b)».
La fuente usa listas Markdown reales de Pandoc, no letras insertadas dentro de
una fórmula. `styles.css` conserva ambos paréntesis en HTML mediante un estilo de
contador.

## Lectura rápida de propiedades y proposiciones

El enunciado presenta primero el título numerado y las condiciones comunes. Las propiedades se separan en incisos `(a), (b), (c)`; cuando tienen un nombre breve, este se destaca en negrita en su propia línea. La fórmula principal de cada inciso se escribe en matemática desplegada, mientras que las condiciones y las referencias breves permanecen en línea. Las restricciones particulares se conservan junto a la propiedad correspondiente.

Los cocientes de las fórmulas se escriben como fracciones con `\frac{u}{v}`, en lugar de `u/v`. En QMD se usa `$$...$$` para obtener el entorno desplegado equivalente a `\[...\]` en la salida TeX/MathJax. Dentro de una lista, la fórmula se indenta cuatro espacios para que pertenezca al inciso y no interrumpa la enumeración.

~~~markdown
Si $u,v>0$ y $b>0$, con $b\ne1$:

(a) **Producto**

    $$
    \log_b(uv)=\log_b u+\log_b v.
    $$

(b) **Cociente**

    $$
    \log_b\left(\frac{u}{v}\right)=\log_b u-\log_b v.
    $$
~~~

## Identificadores de entornos y modo de lectura

Cada entorno plain, definition o remark declara `data-environment-tag` en su
fuente QMD. El entorno principal conserva el identificador publicado del objeto;
los ejemplos asociados reciben un identificador independiente, registrado con una
relación `aplica` hacia el concepto. La renumeración inicial autorizada unifica todos los códigos desde `0000`,
sin saltos, en orden base 36 (`0009`, `000A`, …, `000Z`, `0010`). Las anclas
y las relaciones se actualizan junto con sus códigos. Los identificadores nuevos se asignan una vez y no se recalculan al
renderizar: no deben renombrarse ni reutilizarse.

En HTML, el código se muestra sin la palabra TAG y se oculta inicialmente. Un
control «Mostrar identificadores» al comienzo de las páginas con objetos permite
activar todos sus códigos. La preferencia se guarda en el navegador, si permite
almacenamiento local, y se comparte entre páginas y pestañas. Con el almacenamiento
bloqueado, el control sigue funcionando en la página actual. El código aparece
alineado a la derecha dentro del entorno, con el mismo estilo en móvil y escritorio.
Los títulos de los entornos son enlaces permanentes aun cuando el código está
oculto. El control no aparece en páginas que no contienen objetos identificables.

Para asignar el siguiente código libre, ejecutar `python scripts/build_registry.py --next-tag`.
La secuencia es global: no hay prefijos reservados para tipos de objeto.
