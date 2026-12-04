// Catálogo de las 9 señas en Lengua de Señas Colombiana (LSC)
// validadas en vivo sobre la red neuronal Conv1D + Bi-LSTM (best_hybrid_model.keras).

export const SIGN_CATEGORIES = [
  { id: 'all', label: 'Todas (9)' },
  { id: 'saludos', label: 'Saludos y cortesía (3)' },
  { id: 'pronombres', label: 'Pronombres (2)' },
  { id: 'vocabulario', label: 'Estados y vocabulario (4)' },
];

export const QUICK_ACCESS_KEYS = [
  'HOLA',
  'ADIOS',
  'GRACIAS',
  'BIEN',
  'MAL',
  'DONDE',
  'SORDO',
  'YO',
  'NOSOTROS',
];

const FLAT_HAND = {
  thumb: 'upright',
  fingers: ['up', 'up', 'up', 'up'],
  banner: 'MANO PLANA ABIERTA CON DEDOS JUNTOS (LSC)',
};

const OPEN_SPREAD_HAND = {
  thumb: 'side',
  fingers: ['up', 'up', 'up', 'up'],
  spread: true,
  banner: 'MANOS ABIERTAS CON LOS CINCO DEDOS EXTENDIDOS',
};

const THUMB_UP_HAND = {
  thumb: 'upright',
  fingers: ['folded', 'folded', 'folded', 'folded'],
  banner: 'PUÑO CERRADO CON PULGAR ARRIBA (BIEN)',
};

const THUMB_DOWN_HAND = {
  thumb: 'down',
  fingers: ['folded', 'folded', 'folded', 'folded'],
  banner: 'PUÑO CERRADO CON PULGAR HACIA ABAJO (MAL)',
};

const INDEX_HAND = {
  thumb: 'crossed',
  fingers: ['up', 'folded', 'folded', 'folded'],
  banner: 'DEDO ÍNDICE EXTENDIDO, RESTO CERRADO',
};

const VALIDATED_WORD_ENTRIES = [
  {
    id: 42, key: 'HOLA', label: 'Hola', category: 'saludos',
    handshape: 'Mano derecha plana con los dedos juntos a la altura de la sien/mejilla.',
    location: 'Brazo derecho elevado en horizontal junto al rostro, saliendo hacia afuera.',
    movement: 'Proyección limpia desde la sien hacia afuera en saludo militar amplio (LSC).',
    tip: 'Mantén el codo elevado a la altura del hombro y el gesto dentro del encuadre de la cámara.',
    handSpec: FLAT_HAND,
  },
  {
    id: 27, key: 'ADIOS', label: 'Adiós', category: 'saludos',
    handshape: 'Mano derecha abierta con los cinco dedos extendidos y palma al frente.',
    location: 'Elevada al costado derecho a la altura del hombro/cabeza.',
    movement: 'Oscilación lateral fluida y amplia en señal de despedida.',
    tip: 'Mantén la palma bien abierta frente a la cámara sin sacar la mano del borde lateral.',
    handSpec: OPEN_SPREAD_HAND,
  },
  {
    id: 41, key: 'GRACIAS', label: 'Gracias', category: 'saludos',
    handshape: 'Mano derecha plana saliendo del mentón hacia la palma izquierda frente al pecho.',
    location: 'Del mentón al centro del pecho.',
    movement: 'Las yemas tocan suavemente el mentón y bajan hacia adelante hasta posarse sobre la mano izquierda.',
    tip: 'Realiza un recorrido pausado y deja ambas manos visibles al centro del torso.',
    handSpec: FLAT_HAND,
  },
  {
    id: 28, key: 'BIEN', label: 'Bien', category: 'vocabulario',
    handshape: 'Puño derecho cerrado con el pulgar extendido hacia arriba (👍).',
    location: 'Frente al costado derecho del pecho/hombro.',
    movement: 'Postura firme y estable con el pulgar apuntando claramente hacia arriba.',
    tip: 'Mantén la mano ligeramente separada del cuerpo y el pulgar bien vertical para máxima confianza.',
    handSpec: THUMB_UP_HAND,
  },
  {
    id: 43, key: 'MAL', label: 'Mal', category: 'vocabulario',
    handshape: 'Puño derecho cerrado con el pulgar extendido apuntando hacia abajo (👎).',
    location: 'Brazo derecho en horizontal frente al pecho (más abajo, sin tapar la cara).',
    movement: 'Sostén el antebrazo horizontal a la altura del pecho girando el pulgar hacia abajo.',
    tip: 'Clave del modelo: hazla a la altura del pecho, no tan cerca del rostro, con el pulgar bien abajo.',
    handSpec: THUMB_DOWN_HAND,
  },
  {
    id: 38, key: 'DONDE', label: 'Dónde', category: 'vocabulario',
    handshape: 'Ambas manos abiertas con los dedos extendidos y palmas mirando hacia arriba.',
    location: 'A ambos costados del torso, a la altura del pecho/cintura.',
    movement: 'Balanceo horizontal suave hacia los lados con expresión facial interrogativa.',
    tip: 'Abre ambos brazos de forma simétrica manteniendo las dos manos dentro del encuadre.',
    handSpec: OPEN_SPREAD_HAND,
  },
  {
    id: 50, key: 'SORDO', label: 'Sordo', category: 'vocabulario',
    handshape: 'Dedo índice derecho extendido; demás dedos recogidos.',
    location: 'Desde la oreja derecha hacia la comisura de la boca/mentón.',
    movement: 'Desplazamiento secuencial limpio tocando la zona del oído y luego junto a la boca.',
    tip: 'Haz el recorrido pausado cerca del rostro sin cubrir por completo el mentón.',
    handSpec: INDEX_HAND,
  },
  {
    id: 54, key: 'YO', label: 'Yo', category: 'pronombres',
    handshape: 'Dedo índice derecho extendido apuntando hacia el propio pecho.',
    location: 'Centro del torso (esternón).',
    movement: 'Señalamiento directo y estable tocando el centro del pecho.',
    tip: 'Sostén el índice señalando tu pecho durante un segundo completo para estabilizar el buffer.',
    handSpec: INDEX_HAND,
  },
  {
    id: 44, key: 'NOSOTROS', label: 'Nosotros', category: 'pronombres',
    handshape: 'Dedo índice derecho extendido (o mano señalando en arco).',
    location: 'Frente al pecho, recorriendo de un hombro al otro.',
    movement: 'Arco horizontal fluido frente al pecho desde un costado hacia el opuesto englobando al grupo.',
    tip: 'Realiza el arco a velocidad moderada para que la ventana de 30 cuadros capture la trayectoria.',
    handSpec: INDEX_HAND,
  },
].map((item) => ({
  ...item,
  defaultZoom: 'body',
}));

export const LSC_SIGN_CATALOG = VALIDATED_WORD_ENTRIES;

export const LSC_SIGN_BY_KEY = LSC_SIGN_CATALOG.reduce((acc, sign) => {
  acc[sign.key] = sign;
  return acc;
}, {});
