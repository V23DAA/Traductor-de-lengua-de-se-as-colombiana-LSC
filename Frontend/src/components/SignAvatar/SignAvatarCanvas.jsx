import React, { useEffect, useRef } from 'react';
import './SignAvatarCanvas.css';

const QUESTION_KEYS = new Set([
  'QUE',
  'CUAL',
  'QUIEN',
  'DONDE',
  'CUANDO',
  'CUANTO',
  'COMO',
  'COMO ESTAS',
]);

function roundRect(ctx, x, y, w, h, r) {
  const radius = Math.min(r, w / 2, h / 2);
  ctx.beginPath();
  ctx.moveTo(x + radius, y);
  ctx.lineTo(x + w - radius, y);
  ctx.quadraticCurveTo(x + w, y, x + w, y + radius);
  ctx.lineTo(x + w, y + h - radius);
  ctx.quadraticCurveTo(x + w, y + h, x + w - radius, y + h);
  ctx.lineTo(x + radius, y + h);
  ctx.quadraticCurveTo(x, y + h, x, y + h - radius);
  ctx.lineTo(x, y + radius);
  ctx.quadraticCurveTo(x, y, x + radius, y);
  ctx.closePath();
}

function getPhaseLabel(signKey, progress) {
  if (signKey === 'HOLA') {
    if (progress < 0.25) return '1. Mano en la sien';
    if (progress < 0.75) return '2. Proyección hacia afuera';
    return '3. Retorno a la sien';
  }
  if (signKey === 'BUENAS TARDES') {
    if (progress < 0.25) return '1. Brazo horizonte';
    if (progress < 0.75) return '2. Sol cayendo en la tarde';
    return '3. Retorno fluido';
  }
  if (signKey === 'BUENAS NOCHES') {
    if (progress < 0.25) return '1. Brazo horizonte';
    if (progress < 0.75) return '2. Sol ocultándose';
    return '3. Retorno fluido';
  }
  if (signKey === 'BUENOS DIAS') {
    if (progress < 0.25) return '1. Inicio en barbilla';
    if (progress < 0.75) return '2. Amanecer ascendente';
    return '3. Retorno fluido';
  }
  if (signKey === 'GRACIAS') {
    if (progress < 0.25) return '1. Yemas en el mentón';
    if (progress < 0.75) return '2. Proyección al frente';
    return '3. Retorno fluido';
  }
  if (signKey === 'PERMISO') {
    if (progress < 0.25) return '1. Palma base horizontal';
    if (progress < 0.75) return '2. Deslizamiento hacia adelante';
    return '3. Retorno fluido';
  }
  if (signKey === 'PORFAVOR' || signKey === 'PERDON') {
    return 'Círculo suave en el pecho';
  }
  if (signKey === 'SORDO') {
    return progress < 0.48 ? '1. Toque en la oreja' : '2. Toque en la boca';
  }
  if (signKey === 'LETRA_M') return '3 dedos doblados sobre el pulgar';
  if (signKey === 'LETRA_N') return '2 dedos doblados sobre el pulgar';
  if (signKey === 'LETRA_Ñ') return 'Postura de N con oscilación lateral';
  if (signKey === 'LETRA_J') return 'Meñique trazando curva de la J';
  if (signKey === 'LETRA_Z') return 'Índice trazando zigzag de la Z';
  if (signKey.startsWith('LETRA_')) return 'Configuración dactilológica estática';
  if (progress < 0.25) return 'Paso 1: Postura inicial';
  if (progress < 0.75) return 'Paso 2: Trayectoria principal';
  return 'Paso 3: Retorno';
}

function drawTorso(ctx, cx, hy, slx, srx, sy) {
  ctx.save();
  // Cuello
  ctx.fillStyle = '#1f2937';
  ctx.fillRect(cx - 14, hy + 28, 28, 34);

  // Torso
  const torsoGrad = ctx.createLinearGradient(0, sy, 0, sy + 175);
  torsoGrad.addColorStop(0, '#0f766e');
  torsoGrad.addColorStop(1, '#111827');
  ctx.fillStyle = torsoGrad;
  ctx.strokeStyle = '#10b981';
  ctx.lineWidth = 2.5;

  ctx.beginPath();
  ctx.moveTo(slx - 14, sy);
  ctx.lineTo(srx + 14, sy);
  ctx.lineTo(cx + 64, sy + 172);
  ctx.lineTo(cx - 64, sy + 172);
  ctx.closePath();
  ctx.fill();
  ctx.stroke();

  // Emblema LSC en pecho
  ctx.fillStyle = 'rgba(16, 185, 129, 0.18)';
  ctx.beginPath();
  ctx.arc(cx, sy + 52, 20, 0, Math.PI * 2);
  ctx.fill();
  ctx.strokeStyle = 'rgba(16, 185, 129, 0.45)';
  ctx.lineWidth = 1.5;
  ctx.stroke();

  ctx.fillStyle = '#a7f3d0';
  ctx.font = '700 10px Segoe UI, sans-serif';
  ctx.textAlign = 'center';
  ctx.fillText('LSC', cx, sy + 56);
  ctx.restore();
}

function drawHead(ctx, x, y, tSec, signKey) {
  ctx.save();
  const headGrad = ctx.createLinearGradient(x, y - 44, x, y + 44);
  headGrad.addColorStop(0, '#10b981');
  headGrad.addColorStop(1, '#047857');
  ctx.fillStyle = headGrad;
  ctx.strokeStyle = '#6ee7b7';
  ctx.lineWidth = 2.5;
  roundRect(ctx, x - 42, y - 44, 84, 88, 22);
  ctx.fill();
  ctx.stroke();

  // Visor oscuro
  ctx.fillStyle = '#0b1220';
  roundRect(ctx, x - 33, y - 27, 66, 54, 13);
  ctx.fill();

  // Cejas (fruncidas en preguntas LSC)
  const isQuestion = QUESTION_KEYS.has(signKey);
  ctx.strokeStyle = '#34d399';
  ctx.lineWidth = 2.2;
  ctx.lineCap = 'round';
  ctx.beginPath();
  if (isQuestion) {
    ctx.moveTo(x - 21, y - 14);
    ctx.lineTo(x - 8, y - 10);
    ctx.moveTo(x + 8, y - 10);
    ctx.lineTo(x + 21, y - 14);
  } else {
    ctx.moveTo(x - 21, y - 15);
    ctx.lineTo(x - 8, y - 17);
    ctx.moveTo(x + 8, y - 17);
    ctx.lineTo(x + 21, y - 15);
  }
  ctx.stroke();

  // Ojos con parpadeo natural cada 3.5 s
  const isBlinking = (tSec % 3.5) > 3.36;
  ctx.fillStyle = '#34d399';
  if (!isBlinking) {
    ctx.beginPath();
    ctx.arc(x - 14, y - 4, 6.2, 0, Math.PI * 2);
    ctx.arc(x + 14, y - 4, 6.2, 0, Math.PI * 2);
    ctx.fill();
    ctx.fillStyle = '#ffffff';
    ctx.beginPath();
    ctx.arc(x - 16, y - 6, 2, 0, Math.PI * 2);
    ctx.arc(x + 12, y - 6, 2, 0, Math.PI * 2);
    ctx.fill();
  } else {
    ctx.strokeStyle = '#34d399';
    ctx.lineWidth = 2.6;
    ctx.beginPath();
    ctx.moveTo(x - 20, y - 4);
    ctx.lineTo(x - 8, y - 4);
    ctx.moveTo(x + 8, y - 4);
    ctx.lineTo(x + 20, y - 4);
    ctx.stroke();
  }

  // Expresión bucal
  ctx.strokeStyle = '#34d399';
  ctx.lineWidth = 2.2;
  ctx.beginPath();
  if (signKey === 'MAL') {
    ctx.arc(x, y + 18, 9, Math.PI + 0.3, -0.3);
  } else {
    ctx.arc(x, y + 10, 10, 0.2, Math.PI - 0.2);
  }
  ctx.stroke();
  ctx.restore();
}

function drawArm(ctx, sx, sy, ex, ey, wx, wy) {
  ctx.save();
  ctx.lineCap = 'round';
  ctx.lineJoin = 'round';

  // Brazo superior (hombro -> codo)
  ctx.strokeStyle = '#3b82f6';
  ctx.lineWidth = 13;
  ctx.beginPath();
  ctx.moveTo(sx, sy);
  ctx.lineTo(ex, ey);
  ctx.stroke();

  // Antebrazo (codo -> muñeca)
  ctx.strokeStyle = '#10b981';
  ctx.lineWidth = 11;
  ctx.beginPath();
  ctx.moveTo(ex, ey);
  ctx.lineTo(wx, wy);
  ctx.stroke();

  // Articulaciones
  ctx.fillStyle = '#f8fafc';
  [
    [sx, sy, 6],
    [ex, ey, 5.5],
    [wx, wy, 5.5],
  ].forEach(([px, py, r]) => {
    ctx.beginPath();
    ctx.arc(px, py, r, 0, Math.PI * 2);
    ctx.fill();
  });
  ctx.restore();
}

function drawHandSymbol(ctx, x, y, cfg) {
  ctx.save();
  ctx.translate(x, y);
  if (cfg.angle) ctx.rotate(cfg.angle);

  ctx.fillStyle = '#10b981';
  ctx.strokeStyle = '#a7f3d0';
  ctx.lineWidth = 2;
  ctx.beginPath();
  ctx.arc(0, 0, 14, 0, Math.PI * 2);
  ctx.fill();
  ctx.stroke();

  if (cfg.isM || cfg.isN) {
    const count = cfg.isM ? 3 : 2;
    ctx.strokeStyle = '#f59e0b';
    ctx.lineWidth = 3.5;
    ctx.lineCap = 'round';
    for (let i = 0; i < count; i += 1) {
      const offX = (i - (count - 1) / 2) * 8.5;
      ctx.beginPath();
      ctx.moveTo(offX, 2);
      ctx.lineTo(offX, 22);
      ctx.stroke();
    }
  } else if (cfg.isPointing) {
    ctx.strokeStyle = '#34d399';
    ctx.lineWidth = 4.5;
    ctx.lineCap = 'round';
    ctx.beginPath();
    ctx.moveTo(0, -4);
    ctx.lineTo(0, -28);
    ctx.stroke();
  } else if (cfg.open) {
    ctx.strokeStyle = '#34d399';
    ctx.lineWidth = 3.5;
    ctx.lineCap = 'round';
    for (let i = -2; i <= 2; i += 1) {
      ctx.beginPath();
      ctx.moveTo(i * 5, -5);
      ctx.lineTo(i * 7.5, -24);
      ctx.stroke();
    }
  }
  ctx.restore();
}

function drawMotionArrow(ctx, fx, fy, tx, ty, color, label) {
  ctx.save();
  ctx.strokeStyle = color;
  ctx.fillStyle = color;
  ctx.lineWidth = 2.6;
  ctx.setLineDash([6, 4]);

  const midX = (fx + tx) / 2;
  const midY = (fy + ty) / 2 - 22;

  ctx.beginPath();
  ctx.moveTo(fx, fy);
  ctx.quadraticCurveTo(midX, midY, tx, ty);
  ctx.stroke();

  // Punta de flecha
  ctx.setLineDash([]);
  const angle = Math.atan2(ty - midY, tx - midX);
  ctx.beginPath();
  ctx.moveTo(tx, ty);
  ctx.lineTo(tx - 10 * Math.cos(angle - 0.45), ty - 10 * Math.sin(angle - 0.45));
  ctx.lineTo(tx - 10 * Math.cos(angle + 0.45), ty - 10 * Math.sin(angle + 0.45));
  ctx.closePath();
  ctx.fill();

  if (label) {
    ctx.font = '600 11px Segoe UI, sans-serif';
    ctx.textAlign = 'center';
    const textWidth = ctx.measureText(label).width;
    const pillX = midX - textWidth / 2 - 8;
    const pillY = midY - 22;
    ctx.fillStyle = 'rgba(15, 23, 42, 0.88)';
    roundRect(ctx, pillX, pillY, textWidth + 16, 20, 6);
    ctx.fill();
    ctx.strokeStyle = color;
    ctx.lineWidth = 1;
    ctx.stroke();
    ctx.fillStyle = '#f8fafc';
    ctx.fillText(label, midX, pillY + 14);
  }
  ctx.restore();
}

function renderFullBodyView(ctx, W, H, p, ease, tSec, signKey) {
  const cx = W / 2;
  const headX = cx;
  const headY = 108;
  const shLX = cx - 78;
  const shRX = cx + 78;
  const shY = 174;

  let elLX = cx - 108;
  let elLY = 268;
  let wrLX = cx - 90;
  let wrLY = 342;
  let elRX = cx + 108;
  let elRY = 268;
  let wrRX = cx + 90;
  let wrRY = 342;

  let leftHandConfig = { open: false };
  let rightHandConfig = { open: true, angle: 0 };
  let motionArrow = null;

  if (signKey === 'BUENAS TARDES') {
    elLX = cx - 74;
    elLY = 258;
    wrLX = cx - 8;
    wrLY = 258;
    leftHandConfig = { open: true, angle: -Math.PI / 2 };

    const startX = cx - 16;
    const startY = 198;
    const endX = cx + 95;
    const endY = 278;
    wrRX = startX + (endX - startX) * ease;
    wrRY = startY + (endY - startY) * ease + Math.sin(ease * Math.PI) * 20;
    elRX = cx + 68 + Math.sin(ease * Math.PI) * 18;
    elRY = 240;
    rightHandConfig = { open: true, angle: -0.2 - ease * 0.4 };
    motionArrow = { fromX: startX, fromY: startY, toX: endX, toY: endY, color: '#f59e0b', text: 'Sol cayendo (Tardes)' };
  } else if (signKey === 'BUENAS NOCHES') {
    elLX = cx - 80;
    elLY = 258;
    wrLX = cx + 2;
    wrLY = 258;
    leftHandConfig = { open: true, angle: -Math.PI / 2 };

    const startX = cx + 44;
    const startY = 166;
    const endX = cx - 10;
    const endY = 280;
    wrRX = startX + (endX - startX) * ease;
    wrRY = startY + (endY - startY) * ease - Math.sin(ease * Math.PI) * 26;
    elRX = cx + 82;
    elRY = 220;
    rightHandConfig = { open: true, angle: 0.3 + ease * 0.45 };
    motionArrow = { fromX: startX, fromY: startY, toX: endX, toY: endY, color: '#60a5fa', text: 'Ocultamiento (Noches)' };
  } else if (signKey === 'BUENOS DIAS') {
    const startX = cx;
    const startY = 162;
    const endX = cx + 96;
    const endY = 118;
    wrRX = startX + (endX - startX) * ease;
    wrRY = startY + (endY - startY) * ease - Math.sin(ease * Math.PI) * 20;
    elRX = cx + 64 + ease * 22;
    elRY = 238 - ease * 18;
    rightHandConfig = { open: true, angle: -0.3 + ease * 0.4 };
    motionArrow = { fromX: startX, fromY: startY, toX: endX, toY: endY, color: '#38bdf8', text: 'Amanecer ascendente' };
  } else if (signKey === 'HOLA') {
    // En LSC: nace en la sien derecha y se proyecta hacia afuera y adelante
    const startX = cx + 46;
    const startY = 100;
    const endX = cx + 148;
    const endY = 128;
    wrRX = startX + (endX - startX) * ease;
    wrRY = startY + (endY - startY) * ease - Math.sin(ease * Math.PI) * 10;
    elRX = cx + 80 + ease * 40;
    elRY = 186 + ease * 26;
    rightHandConfig = { open: true, angle: -0.25 + ease * 0.5 };
    motionArrow = { fromX: startX, fromY: startY, toX: endX, toY: endY, color: '#10b981', text: 'De la sien hacia afuera (LSC)' };
  } else if (signKey === 'GRACIAS') {
    const startX = cx;
    const startY = 152;
    const endX = cx + 10;
    const endY = 232;
    wrRX = startX + (endX - startX) * ease;
    wrRY = startY + (endY - startY) * ease;
    elRX = cx + 52;
    elRY = 244;
    rightHandConfig = { open: true, angle: 0.1 };
    motionArrow = { fromX: startX, fromY: startY, toX: endX, toY: endY, color: '#f43f5e', text: 'Del mentón hacia adelante' };
  } else if (signKey === 'PERMISO') {
    elLX = cx - 78;
    elLY = 260;
    wrLX = cx - 8;
    wrLY = 260;
    leftHandConfig = { open: true, angle: -Math.PI / 2 };

    const startX = cx - 42;
    const startY = 244;
    const endX = cx + 46;
    const endY = 244;
    wrRX = startX + (endX - startX) * ease;
    wrRY = startY;
    elRX = cx + 70;
    elRY = 278;
    rightHandConfig = { open: true, angle: -Math.PI / 4 };
    motionArrow = { fromX: startX, fromY: startY, toX: endX, toY: endY, color: '#a78bfa', text: 'Deslizar pidiendo paso' };
  } else if (signKey === 'PORFAVOR' || signKey === 'PERDON') {
    const angle = p * Math.PI * 2;
    wrRX = cx + Math.cos(angle) * 22;
    wrRY = 216 + Math.sin(angle) * 15;
    elRX = cx + 76;
    elRY = 264;
    rightHandConfig = { open: true, angle: -0.1 };
    motionArrow = {
      fromX: cx - 22,
      fromY: 216,
      toX: cx + 22,
      toY: 216,
      color: signKey === 'PORFAVOR' ? '#a855f7' : '#fb7185',
      text: signKey === 'PORFAVOR' ? 'Círculo suave en el pecho' : 'Disculpa circular en el pecho',
    };
  } else if (signKey === 'BIENVENIDO') {
    const inSweep = (1 - ease) * 44;
    wrLX = cx - 88 + inSweep;
    wrLY = 216 + (1 - ease) * 18;
    wrRX = cx + 88 - inSweep;
    wrRY = 216 + (1 - ease) * 18;
    elLX = cx - 108;
    elLY = 260;
    elRX = cx + 108;
    elRY = 260;
    leftHandConfig = { open: true, angle: 0.3 - ease * 0.3 };
    rightHandConfig = { open: true, angle: -0.3 + ease * 0.3 };
    motionArrow = { fromX: cx + 88, fromY: 234, toX: cx + 44, toY: 216, color: '#06b6d4', text: 'Acogida hacia el pecho' };
  } else if (signKey === 'ADIOS') {
    const wave = Math.sin(p * Math.PI * 6) * 20;
    wrRX = cx + 108 + wave;
    wrRY = 124 + Math.abs(wave) * 0.2;
    elRX = cx + 114;
    elRY = 208;
    rightHandConfig = { open: true, angle: wave * 0.02 };
    motionArrow = { fromX: cx + 88, fromY: 124, toX: cx + 128, toY: 124, color: '#38bdf8', text: 'Despedida en vaivén' };
  } else if (signKey === 'BIEN') {
    const startX = cx;
    const startY = 154;
    const endX = cx + 44;
    const endY = 210;
    wrRX = startX + (endX - startX) * ease;
    wrRY = startY + (endY - startY) * ease;
    elRX = cx + 64;
    elRY = 244;
    rightHandConfig = { open: true, angle: 0.2 };
    motionArrow = { fromX: startX, fromY: startY, toX: endX, toY: endY, color: '#10b981', text: 'Proyección afirmativa' };
  } else if (signKey === 'MAL') {
    const startX = cx;
    const startY = 154;
    const endX = cx + 46;
    const endY = 226;
    wrRX = startX + (endX - startX) * ease;
    wrRY = startY + (endY - startY) * ease;
    elRX = cx + 68;
    elRY = 246;
    rightHandConfig = { open: true, angle: (Math.PI / 2) * ease };
    motionArrow = { fromX: startX, fromY: startY, toX: endX, toY: endY, color: '#ef4444', text: 'Giro de palma hacia abajo' };
  } else if (signKey === 'SORDO') {
    const earX = cx + 46;
    const earY = 108;
    const lipX = cx + 14;
    const lipY = 144;
    wrRX = earX + (lipX - earX) * ease;
    wrRY = earY + (lipY - earY) * ease;
    elRX = cx + 86;
    elRY = 200;
    rightHandConfig = { open: false, isPointing: true, angle: -0.25 };
    motionArrow = { fromX: earX, fromY: earY, toX: lipX, toY: lipY, color: '#f59e0b', text: 'Oreja hacia la boca' };
  } else if (signKey === 'YO') {
    wrRX = cx + 14 - ease * 14;
    wrRY = 212 + Math.sin(ease * Math.PI) * 6;
    elRX = cx + 68;
    elRY = 258;
    rightHandConfig = { open: false, isPointing: true, angle: -Math.PI / 2 };
    motionArrow = { fromX: cx + 44, fromY: 212, toX: cx, toY: 212, color: '#10b981', text: 'Señalar el propio pecho' };
  } else if (signKey === 'TU' || signKey === 'USTED') {
    const startX = cx + 32;
    const startY = 222;
    const endX = cx + 46;
    const endY = 176;
    wrRX = startX + (endX - startX) * ease;
    wrRY = startY + (endY - startY) * ease;
    elRX = cx + 72;
    elRY = 246;
    rightHandConfig = { open: false, isPointing: true, angle: 0.1 };
    motionArrow = { fromX: startX, fromY: startY, toX: endX, toY: endY, color: '#38bdf8', text: 'Señalar al interlocutor' };
  } else if (signKey === 'EL' || signKey === 'ELLA') {
    const startX = cx + 42;
    const startY = 212;
    const endX = cx + 102;
    const endY = 194;
    wrRX = startX + (endX - startX) * ease;
    wrRY = startY + (endY - startY) * ease;
    elRX = cx + 82;
    elRY = 250;
    rightHandConfig = { open: false, isPointing: true, angle: 0.45 };
    motionArrow = { fromX: startX, fromY: startY, toX: endX, toY: endY, color: '#38bdf8', text: 'Referencia lateral' };
  } else if (signKey === 'NOSOTROS') {
    const arc = ease * Math.PI;
    wrRX = cx + Math.cos(arc) * 56;
    wrRY = 212 - Math.sin(arc) * 20;
    elRX = cx + 74;
    elRY = 260;
    rightHandConfig = { open: false, isPointing: true, angle: -0.2 };
    motionArrow = { fromX: cx + 56, fromY: 212, toX: cx - 56, toY: 212, color: '#10b981', text: 'Arco inclusivo' };
  } else if (signKey === 'USTEDES') {
    const sweep = (ease - 0.5) * 84;
    wrRX = cx + sweep;
    wrRY = 192 + Math.sin(ease * Math.PI) * 10;
    elRX = cx + 72;
    elRY = 250;
    rightHandConfig = { open: false, isPointing: true, angle: 0.1 };
    motionArrow = { fromX: cx - 42, fromY: 192, toX: cx + 42, toY: 192, color: '#38bdf8', text: 'Barrido hacia la audiencia' };
  } else if (signKey === 'COMO ESTAS' || signKey === 'COMO' || signKey === 'DONDE') {
    const spread = ease * 32;
    wrLX = cx - 48 - spread;
    wrLY = 230;
    wrRX = cx + 48 + spread;
    wrRY = 230;
    elLX = cx - 90;
    elLY = 270;
    elRX = cx + 90;
    elRY = 270;
    leftHandConfig = { open: true, angle: -0.35 - ease * 0.4 };
    rightHandConfig = { open: true, angle: 0.35 + ease * 0.4 };
    motionArrow = { fromX: cx + 48, fromY: 230, toX: cx + 80, toY: 230, color: '#f59e0b', text: 'Palmas rotando hacia afuera' };
  } else if (QUESTION_KEYS.has(signKey)) {
    const shimmer = Math.sin(p * Math.PI * 8) * 10;
    wrRX = cx + 48 + shimmer;
    wrRY = 218 + Math.abs(shimmer) * 0.3;
    elRX = cx + 78;
    elRY = 258;
    rightHandConfig = { open: true, angle: 0.25 + shimmer * 0.02 };
    motionArrow = { fromX: cx + 34, fromY: 218, toX: cx + 62, toY: 218, color: '#eab308', text: 'Gesto interrogativo LSC' };
  } else if (signKey === 'LETRA_M' || signKey === 'LETRA_N' || signKey === 'LETRA_Ñ') {
    const sway = signKey === 'LETRA_Ñ' ? Math.sin(p * Math.PI * 6) * 14 : 0;
    wrRX = cx + 42 + sway;
    wrRY = 200 + Math.sin(ease * Math.PI) * 5;
    elRX = cx + 80;
    elRY = 258;
    rightHandConfig = { open: false, isM: signKey === 'LETRA_M', isN: signKey !== 'LETRA_M' };
  } else {
    // Letras del abecedario en vista de cuerpo
    wrRX = cx + 66;
    wrRY = 196 + Math.sin(ease * Math.PI) * 8;
    elRX = cx + 92;
    elRY = 256;
    rightHandConfig = { open: true, angle: 0 };
  }

  drawTorso(ctx, cx, headY, shLX, shRX, shY);
  drawArm(ctx, shLX, shY, elLX, elLY, wrLX, wrLY);
  drawHandSymbol(ctx, wrLX, wrLY, leftHandConfig);
  drawArm(ctx, shRX, shY, elRX, elRY, wrRX, wrRY);
  drawHandSymbol(ctx, wrRX, wrRY, rightHandConfig);
  drawHead(ctx, headX, headY, tSec, signKey);

  if (motionArrow) {
    drawMotionArrow(ctx, motionArrow.fromX, motionArrow.fromY, motionArrow.toX, motionArrow.toY, motionArrow.color, motionArrow.text);
  }
}

function drawZoomFinger(ctx, x, y, w, h, state, label) {
  ctx.save();
  const isActive = state === 'up' || state === 'down' || state === 'side' || state === 'curved';
  ctx.fillStyle = isActive ? '#34d399' : '#1e293b';
  ctx.strokeStyle = isActive ? '#a7f3d0' : '#475569';
  ctx.lineWidth = 2;

  roundRect(ctx, x, y, w, h, 9);
  ctx.fill();
  ctx.stroke();

  // Articulación / nudillo
  ctx.fillStyle = isActive ? 'rgba(255,255,255,0.45)' : 'rgba(148,163,184,0.25)';
  ctx.beginPath();
  ctx.arc(x + w / 2, y + h / 2, 3.2, 0, Math.PI * 2);
  ctx.fill();

  if (label) {
    ctx.fillStyle = '#e2e8f0';
    ctx.font = '600 9.5px Segoe UI, sans-serif';
    ctx.textAlign = 'center';
    const labelY = state === 'up' ? y - 8 : y + h + 13;
    ctx.fillText(label, x + w / 2, labelY);
  }
  ctx.restore();
}

function drawHandBanner(ctx, y, text, color) {
  ctx.save();
  ctx.font = '700 11.5px Segoe UI, sans-serif';
  ctx.textAlign = 'center';
  const w = Math.max(260, ctx.measureText(text).width + 36);
  ctx.fillStyle = 'rgba(15, 23, 42, 0.9)';
  roundRect(ctx, -w / 2, y - 16, w, 30, 10);
  ctx.fill();
  ctx.strokeStyle = color;
  ctx.lineWidth = 1.5;
  ctx.stroke();
  ctx.fillStyle = '#f8fafc';
  ctx.fillText(text, 0, y + 3);
  ctx.restore();
}

function renderHandZoomView(ctx, W, H, p, ease, sign) {
  const cx = W / 2;
  const cy = H / 2 + 12;

  ctx.save();
  ctx.fillStyle = '#94a3b8';
  ctx.font = '600 11px Segoe UI, sans-serif';
  ctx.textAlign = 'center';
  ctx.fillText('VISTA DETALLADA DE CONFIGURACIÓN DE DEDOS (LSC)', cx, 32);

  const spec = sign?.handSpec || {
    thumb: 'side',
    fingers: ['up', 'up', 'up', 'up'],
    banner: `${(sign?.label || sign?.key || '').toUpperCase()} — CONFIGURACIÓN DE MANO`,
  };

  // Pequeña traslación dinámica para J, Z o Ñ
  let offsetX = 0;
  let offsetY = 0;
  if (spec.motion === 'wave_enie') {
    offsetX = Math.sin(p * Math.PI * 6) * 20;
  } else if (spec.motion === 'curve_j') {
    offsetX = -Math.sin(ease * Math.PI) * 24;
    offsetY = Math.sin(ease * Math.PI) * 20;
  } else if (spec.motion === 'zigzag_z') {
    if (p < 0.33) {
      offsetX = -26 + (p / 0.33) * 52;
      offsetY = -20;
    } else if (p < 0.66) {
      const k = (p - 0.33) / 0.33;
      offsetX = 26 - k * 52;
      offsetY = -20 + k * 40;
    } else {
      const k = (p - 0.66) / 0.34;
      offsetX = -26 + k * 52;
      offsetY = 20;
    }
  }

  ctx.translate(cx + offsetX, cy + offsetY);

  // Palma
  const palmW = 114;
  const palmH = 116;
  const palmGrad = ctx.createLinearGradient(0, -palmH / 2, 0, palmH / 2);
  palmGrad.addColorStop(0, '#0f766e');
  palmGrad.addColorStop(1, '#1e3a8a');
  ctx.fillStyle = palmGrad;
  ctx.strokeStyle = '#34d399';
  ctx.lineWidth = 2.5;
  roundRect(ctx, -palmW / 2, -palmH / 2, palmW, palmH, 22);
  ctx.fill();
  ctx.stroke();

  // Dibujar los 4 dedos principales (Índice, Medio, Anular, Meñique)
  const names = ['Índ.', 'Med.', 'Anul.', 'Meñ.'];
  const baseX = [-44, -17, 10, 35];
  const heights = [74, 80, 74, 62];
  const widths = [21, 21, 20, 18];

  spec.fingers.forEach((state, idx) => {
    const spreadShift = spec.spread ? (idx - 1.5) * 6 : 0;
    const x = baseX[idx] + spreadShift;
    const w = widths[idx];

    if (state === 'up') {
      const crossShift = spec.crossedR && idx === 1 ? -14 : 0;
      drawZoomFinger(ctx, x + crossShift, -palmH / 2 - heights[idx] + 8, w, heights[idx], 'up', names[idx]);
    } else if (state === 'down') {
      drawZoomFinger(ctx, x, -palmH / 2 + 4, w, 66, 'down', names[idx]);
    } else if (state === 'curved') {
      drawZoomFinger(ctx, x, -palmH / 2 - 28, w, 46, 'curved', names[idx]);
    } else if (state === 'side') {
      drawZoomFinger(ctx, -palmW / 2 - 58, -palmH / 2 + 6 + idx * 24, 62, 20, 'side', names[idx]);
    } else {
      // folded
      drawZoomFinger(ctx, x, -palmH / 2 + 16, w, 28, 'folded', '');
    }
  });

  // Dibujar pulgar según especificación
  if (spec.thumb === 'upright') {
    drawZoomFinger(ctx, -palmW / 2 - 22, -26, 22, 62, 'up', 'Pulgar');
  } else if (spec.thumb === 'side') {
    drawZoomFinger(ctx, -palmW / 2 - 56, 4, 58, 22, 'side', 'Pulgar');
  } else if (spec.thumb === 'crossed') {
    drawZoomFinger(ctx, -38, 8, 72, 22, 'curved', 'Pulgar');
  } else if (spec.thumb === 'curved') {
    drawZoomFinger(ctx, -palmW / 2 - 18, 2, 34, 46, 'curved', 'Pulgar');
  } else {
    // hidden (debajo de dedos en M, N, Ñ, P, Q, T)
    ctx.save();
    ctx.fillStyle = 'rgba(245, 158, 11, 0.25)';
    ctx.strokeStyle = '#f59e0b';
    ctx.lineWidth = 2;
    ctx.setLineDash([4, 3]);
    roundRect(ctx, -46, 16, 42, 24, 9);
    ctx.fill();
    ctx.stroke();
    ctx.setLineDash([]);
    ctx.fillStyle = '#fde68a';
    ctx.font = '600 9px Segoe UI, sans-serif';
    ctx.textAlign = 'center';
    ctx.fillText('Pulgar oculto', -25, 52);
    ctx.restore();
  }

  // Indicador visual de círculo cerrado para Letra O
  if (spec.closedO) {
    ctx.strokeStyle = '#f59e0b';
    ctx.lineWidth = 2.5;
    ctx.setLineDash([5, 4]);
    ctx.beginPath();
    ctx.arc(-8, -14, 36, 0, Math.PI * 2);
    ctx.stroke();
    ctx.setLineDash([]);
  }

  // Restaurar traslación antes del cartel inferior para que el texto quede quieto
  ctx.translate(-offsetX, -offsetY);
  drawHandBanner(ctx, 134, spec.banner, '#10b981');
  ctx.restore();
}

const SignAvatarCanvas = ({ sign, zoomMode, isPlaying, speed, resetSignal }) => {
  const canvasRef = useRef(null);
  const phaseRef = useRef(null);
  const animTimeRef = useRef(0);
  const lastFrameRef = useRef(performance.now());

  useEffect(() => {
    animTimeRef.current = 0;
  }, [sign?.key, resetSignal]);

  useEffect(() => {
    let rafId;
    const canvas = canvasRef.current;
    if (!canvas) return undefined;
    const ctx = canvas.getContext('2d');

    const loop = (now) => {
      rafId = requestAnimationFrame(loop);
      const dt = Math.min((now - lastFrameRef.current) / 1000, 0.1);
      lastFrameRef.current = now;

      if (isPlaying) {
        animTimeRef.current += dt * speed;
      }

      const tSec = animTimeRef.current;
      const W = canvas.width;
      const H = canvas.height;
      ctx.clearRect(0, 0, W, H);

      // Fondo oscuro limpio consistente con SignTech
      const bgGrad = ctx.createRadialGradient(W / 2, H / 2, 30, W / 2, H / 2, W * 0.72);
      bgGrad.addColorStop(0, '#141922');
      bgGrad.addColorStop(1, '#0b0d10');
      ctx.fillStyle = bgGrad;
      ctx.fillRect(0, 0, W, H);

      // Rejilla sutil
      ctx.strokeStyle = 'rgba(16, 185, 129, 0.055)';
      ctx.lineWidth = 1;
      for (let x = 0; x < W; x += 40) {
        ctx.beginPath();
        ctx.moveTo(x, 0);
        ctx.lineTo(x, H);
        ctx.stroke();
      }
      for (let y = 0; y < H; y += 40) {
        ctx.beginPath();
        ctx.moveTo(0, y);
        ctx.lineTo(W, y);
        ctx.stroke();
      }

      const cycleDuration = 2.4;
      const progress = (tSec % cycleDuration) / cycleDuration;
      const ease = (1 - Math.cos(progress * Math.PI * 2)) / 2;

      if (phaseRef.current && sign) {
        phaseRef.current.textContent = getPhaseLabel(sign.key, progress);
      }

      if (zoomMode === 'hand') {
        renderHandZoomView(ctx, W, H, progress, ease, sign);
      } else {
        renderFullBodyView(ctx, W, H, progress, ease, tSec, sign?.key || 'HOLA');
      }
    };

    lastFrameRef.current = performance.now();
    rafId = requestAnimationFrame(loop);
    return () => cancelAnimationFrame(rafId);
  }, [sign, zoomMode, isPlaying, speed]);

  return (
    <div className="avatar-stage">
      <canvas ref={canvasRef} width={600} height={420} className="avatar-canvas" />
      <div className="avatar-badge-top">
        <span className="avatar-live-dot" />
        <span className="avatar-sign-name">{sign?.label || 'Seña LSC'}</span>
        <span className="avatar-sign-code">#{sign?.id}</span>
      </div>
      <div className="avatar-phase-pill">
        <span className="phase-prefix">Fase:</span>{' '}
        <span ref={phaseRef} className="phase-value">
          Postura inicial
        </span>
      </div>
    </div>
  );
};

export default SignAvatarCanvas;
