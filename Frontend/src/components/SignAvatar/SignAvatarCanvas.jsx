import React, { useEffect, useRef } from 'react';
import './SignAvatarCanvas.css';

const QUESTION_KEYS = new Set(['DONDE']);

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
    if (progress < 0.28) return '1. Mano plana junto a la sien/mejilla';
    if (progress < 0.78) return '2. Saludo militar amplio hacia afuera';
    return '3. Retorno fluido';
  }
  if (signKey === 'ADIOS') {
    if (progress < 0.20) return '1. Mano abierta elevada junto al hombro';
    if (progress < 0.82) return '2. Vaivén amplio de despedida';
    return '3. Retorno fluido';
  }
  if (signKey === 'GRACIAS') {
    if (progress < 0.40) return '1. Yemas tocando el mentón';
    if (progress < 0.86) return '2. Bajar y posar sobre la mano izquierda';
    return '3. Retorno fluido';
  }
  if (signKey === 'BIEN') return 'Puño firme con pulgar hacia arriba (👍)';
  if (signKey === 'MAL') return 'Brazo horizontal al pecho con pulgar abajo (👎)';
  if (signKey === 'DONDE') return 'Ambas manos abiertas a los lados (palmas arriba)';
  if (signKey === 'SORDO') {
    return progress < 0.48 ? '1. Índice en la oreja derecha' : '2. Índice hacia la boca/mentón';
  }
  if (signKey === 'YO') return 'Índice señalando el centro del pecho';
  if (signKey === 'NOSOTROS') return 'Arco horizontal frente al pecho de hombro a hombro';
  return 'Ejecución LSC';
}

function drawTorso(ctx, cx, hy, slx, srx, sy) {
  ctx.save();
  ctx.fillStyle = '#1f2937';
  ctx.fillRect(cx - 14, hy + 28, 28, 34);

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

  ctx.fillStyle = '#0b1220';
  roundRect(ctx, x - 33, y - 27, 66, 54, 13);
  ctx.fill();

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

  ctx.strokeStyle = '#3b82f6';
  ctx.lineWidth = 13;
  ctx.beginPath();
  ctx.moveTo(sx, sy);
  ctx.lineTo(ex, ey);
  ctx.stroke();

  ctx.strokeStyle = '#10b981';
  ctx.lineWidth = 11;
  ctx.beginPath();
  ctx.moveTo(ex, ey);
  ctx.lineTo(wx, wy);
  ctx.stroke();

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

  if (cfg.thumbUp) {
    // Pulgar destacado hacia arriba (BIEN)
    ctx.strokeStyle = '#fde047';
    ctx.lineWidth = 6;
    ctx.lineCap = 'round';
    ctx.beginPath();
    ctx.moveTo(0, -6);
    ctx.lineTo(0, -28);
    ctx.stroke();
  } else if (cfg.thumbDown) {
    // Pulgar destacado hacia abajo (MAL)
    ctx.strokeStyle = '#f87171';
    ctx.lineWidth = 6;
    ctx.lineCap = 'round';
    ctx.beginPath();
    ctx.moveTo(0, 6);
    ctx.lineTo(0, 30);
    ctx.stroke();
  } else if (cfg.isPointing) {
    ctx.strokeStyle = '#34d399';
    ctx.lineWidth = 4.5;
    ctx.lineCap = 'round';
    ctx.beginPath();
    ctx.moveTo(0, -4);
    ctx.lineTo(0, -28);
    ctx.stroke();
  } else if (cfg.flat) {
    ctx.strokeStyle = '#34d399';
    ctx.lineWidth = 3.6;
    ctx.lineCap = 'round';
    for (let i = -1.5; i <= 1.5; i += 1) {
      ctx.beginPath();
      ctx.moveTo(i * 4, -5);
      ctx.lineTo(i * 4.2, -25);
      ctx.stroke();
    }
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

function drawContactRing(ctx, x, y, color) {
  ctx.save();
  ctx.strokeStyle = color;
  ctx.lineWidth = 2.4;
  ctx.setLineDash([4, 3]);
  ctx.beginPath();
  ctx.arc(x, y, 22, 0, Math.PI * 2);
  ctx.stroke();
  ctx.restore();
}

function drawMotionArrow(ctx, fx, fy, tx, ty, color, label, curveLift = -22) {
  ctx.save();
  ctx.strokeStyle = color;
  ctx.fillStyle = color;
  ctx.lineWidth = 2.6;
  ctx.setLineDash([6, 4]);

  const midX = (fx + tx) / 2;
  const midY = (fy + ty) / 2 + curveLift;

  ctx.beginPath();
  ctx.moveTo(fx, fy);
  ctx.quadraticCurveTo(midX, midY, tx, ty);
  ctx.stroke();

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
    const pillX = Math.max(12, Math.min(588 - (textWidth + 16), midX - textWidth / 2 - 8));
    const pillY = Math.max(46, midY - 24);
    ctx.fillStyle = 'rgba(15, 23, 42, 0.9)';
    roundRect(ctx, pillX, pillY, textWidth + 16, 21, 6);
    ctx.fill();
    ctx.strokeStyle = color;
    ctx.lineWidth = 1;
    ctx.stroke();
    ctx.fillStyle = '#f8fafc';
    ctx.fillText(label, pillX + (textWidth + 16) / 2, pillY + 14.5);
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
  let rightHandConfig = { flat: true, angle: 0 };
  let motionArrow = null;
  let contactRing = null;

  if (signKey === 'HOLA') {
    // Validado en video (03:56-04:01): brazo derecho elevado en horizontal junto a sien/mejilla saliendo afuera
    const startX = cx + 44;
    const startY = 112;
    const endX = cx + 178;
    const endY = 92;
    wrRX = startX + (endX - startX) * ease;
    wrRY = startY + (endY - startY) * ease - Math.sin(ease * Math.PI) * 20;
    elRX = cx + 108 + ease * 36;
    elRY = 154 - ease * 10;
    rightHandConfig = { flat: true, angle: -0.3 + ease * 0.65 };
    motionArrow = {
      fromX: startX,
      fromY: startY,
      toX: endX,
      toY: endY,
      color: '#10b981',
      text: 'Saludo militar amplio (LSC)',
      curveLift: -28,
    };
  } else if (signKey === 'ADIOS') {
    // Validado en video (00:30-00:37): mano derecha abierta elevada junto al hombro/cabeza en vaivén
    const wave = Math.sin(p * Math.PI * 6) * 26;
    elRX = cx + 124;
    elRY = 208;
    wrRX = cx + 132 + wave;
    wrRY = 122 + Math.abs(wave) * 0.2;
    rightHandConfig = { open: true, angle: wave * 0.018 };
    motionArrow = {
      fromX: cx + 104,
      fromY: 118,
      toX: cx + 160,
      toY: 118,
      color: '#38bdf8',
      text: 'Mano abierta en despedida (LSC)',
      curveLift: -22,
    };
  } else if (signKey === 'GRACIAS') {
    // Validado en video (E04 00:16 -> 00:17): del mentón hacia la palma izquierda al pecho
    elLX = cx - 76;
    elLY = 266;
    wrLX = cx - 10;
    wrLY = 260;
    leftHandConfig = { flat: true, angle: -Math.PI / 2 };

    const startX = cx + 4;
    const startY = 152;
    const endX = cx - 4;
    const endY = 248;
    wrRX = startX + (endX - startX) * ease;
    wrRY = startY + (endY - startY) * ease;
    elRX = cx + 64 + ease * 10;
    elRY = 246 + ease * 12;
    rightHandConfig = { flat: true, angle: 0.2 + ease * 0.6 };
    if (ease > 0.7) {
      contactRing = { x: cx - 6, y: 254, color: '#f43f5e' };
    }
    motionArrow = { fromX: startX, fromY: startY, toX: endX, toY: endY, color: '#f43f5e', text: 'Del mentón a la mano izquierda' };
  } else if (signKey === 'BIEN') {
    // Validado en video (E05 00:24 -> 00:26): pulgar arriba firme frente al hombro derecho
    const pulse = Math.sin(ease * Math.PI) * 8;
    elRX = cx + 114;
    elRY = 258;
    wrRX = cx + 106;
    wrRY = 212 - pulse;
    rightHandConfig = { thumbUp: true, angle: 0 };
    motionArrow = {
      fromX: cx + 106,
      fromY: 226,
      toX: cx + 106,
      toY: 180,
      color: '#10b981',
      text: 'Pulgar arriba firme (BIEN)',
      curveLift: 0,
    };
  } else if (signKey === 'MAL') {
    // Validado en video (E31-E32 04:07 -> 04:15): brazo derecho horizontal al pecho con pulgar abajo
    const dip = ease * 16;
    elRX = cx + 124;
    elRY = 236;
    wrRX = cx + 22;
    wrRY = 236 + dip;
    rightHandConfig = { thumbDown: true, angle: 0 };
    motionArrow = {
      fromX: cx + 22,
      fromY: 226,
      toX: cx + 22,
      toY: 274,
      color: '#ef4444',
      text: 'Brazo al pecho + pulgar abajo (MAL)',
      curveLift: 0,
    };
  } else if (signKey === 'DONDE') {
    // Validado en video (E08 00:42 -> 00:44): ambas manos abiertas a los costados palmas arriba
    const spread = ease * 24;
    elLX = cx - 96;
    elLY = 266;
    wrLX = cx - 98 - spread;
    wrLY = 232;
    leftHandConfig = { open: true, angle: -0.65 - ease * 0.25 };

    elRX = cx + 96;
    elRY = 266;
    wrRX = cx + 98 + spread;
    wrRY = 232;
    rightHandConfig = { open: true, angle: 0.65 + ease * 0.25 };
    motionArrow = {
      fromX: cx + 92,
      fromY: 232,
      toX: cx + 132,
      toY: 232,
      color: '#f59e0b',
      text: 'Ambas manos abiertas a los lados',
      curveLift: -20,
    };
  } else if (signKey === 'SORDO') {
    // Validado en video (E30 04:02): de la oreja derecha hacia la boca/mentón
    const earX = cx + 48;
    const earY = 110;
    const lipX = cx + 16;
    const lipY = 148;
    wrRX = earX + (lipX - earX) * ease;
    wrRY = earY + (lipY - earY) * ease;
    elRX = cx + 92;
    elRY = 198;
    rightHandConfig = { isPointing: true, angle: -0.25 };
    motionArrow = { fromX: earX, fromY: earY, toX: lipX, toY: lipY, color: '#f59e0b', text: 'De la oreja hacia la boca' };
  } else if (signKey === 'YO') {
    // Validado en video (detail_yo.jpg 89s-91s): índice señalando el centro del pecho
    wrRX = cx + 22 - ease * 20;
    wrRY = 224;
    elRX = cx + 76;
    elRY = 264;
    rightHandConfig = { isPointing: true, angle: -Math.PI / 2 };
    motionArrow = { fromX: cx + 44, fromY: 224, toX: cx + 2, toY: 224, color: '#10b981', text: 'Señalar el propio pecho' };
  } else if (signKey === 'NOSOTROS') {
    // Validado en video (E12 01:19 -> 01:22): arco horizontal frente al pecho de hombro a hombro
    const arc = ease * Math.PI;
    wrRX = cx + Math.cos(arc) * 58;
    wrRY = 216 - Math.sin(arc) * 18;
    elRX = cx + 76;
    elRY = 262;
    rightHandConfig = { isPointing: true, angle: -0.2 };
    motionArrow = { fromX: cx + 58, fromY: 216, toX: cx - 58, toY: 216, color: '#10b981', text: 'Arco frente al pecho (Nosotros)' };
  }

  drawTorso(ctx, cx, headY, shLX, shRX, shY);
  drawArm(ctx, shLX, shY, elLX, elLY, wrLX, wrLY);
  drawHandSymbol(ctx, wrLX, wrLY, leftHandConfig);
  drawArm(ctx, shRX, shY, elRX, elRY, wrRX, wrRY);
  drawHandSymbol(ctx, wrRX, wrRY, rightHandConfig);
  drawHead(ctx, headX, headY, tSec, signKey);

  if (contactRing) {
    drawContactRing(ctx, contactRing.x, contactRing.y, contactRing.color);
  }
  if (motionArrow) {
    drawMotionArrow(
      ctx,
      motionArrow.fromX,
      motionArrow.fromY,
      motionArrow.toX,
      motionArrow.toY,
      motionArrow.color,
      motionArrow.text,
      motionArrow.curveLift ?? -22
    );
  }
}

function drawZoomFinger(ctx, x, y, w, h, state, label) {
  ctx.save();
  const isActive = state === 'up' || state === 'down' || state === 'side' || state === 'curved';
  ctx.fillStyle = state === 'down' ? '#f87171' : isActive ? '#34d399' : '#1e293b';
  ctx.strokeStyle = state === 'down' ? '#fecaca' : isActive ? '#a7f3d0' : '#475569';
  ctx.lineWidth = 2;

  roundRect(ctx, x, y, w, h, 9);
  ctx.fill();
  ctx.stroke();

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

function renderHandZoomView(ctx, W, H, sign) {
  const cx = W / 2;
  const cy = H / 2 + 10;

  ctx.save();
  ctx.fillStyle = '#94a3b8';
  ctx.font = '600 11px Segoe UI, sans-serif';
  ctx.textAlign = 'center';
  ctx.fillText('CONFIGURACIÓN BASE DE LA MANO (LSC)', cx, 32);

  const spec = sign?.handSpec || {
    thumb: 'side',
    fingers: ['up', 'up', 'up', 'up'],
    banner: `${(sign?.label || sign?.key || '').toUpperCase()} — CONFIGURACIÓN DE MANO`,
  };

  ctx.translate(cx, cy);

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

  const names = ['Índ.', 'Med.', 'Anul.', 'Meñ.'];
  const baseX = [-44, -17, 10, 35];
  const heights = [74, 80, 74, 62];
  const widths = [21, 21, 20, 18];

  spec.fingers.forEach((state, idx) => {
    const spreadShift = spec.spread ? (idx - 1.5) * 6 : 0;
    const x = baseX[idx] + spreadShift;
    const w = widths[idx];

    if (state === 'up') {
      drawZoomFinger(ctx, x, -palmH / 2 - heights[idx] + 8, w, heights[idx], 'up', names[idx]);
    } else if (state === 'curved') {
      drawZoomFinger(ctx, x, -palmH / 2 - 28, w, 46, 'curved', names[idx]);
    } else {
      drawZoomFinger(ctx, x, -palmH / 2 + 16, w, 28, 'folded', '');
    }
  });

  if (spec.thumb === 'upright') {
    drawZoomFinger(ctx, -palmW / 2 - 22, -40, 22, 68, 'up', 'Pulgar');
  } else if (spec.thumb === 'down') {
    drawZoomFinger(ctx, -palmW / 2 - 22, 22, 22, 68, 'down', 'Pulgar abajo');
  } else if (spec.thumb === 'side') {
    drawZoomFinger(ctx, -palmW / 2 - 56, 4, 58, 22, 'side', 'Pulgar');
  } else if (spec.thumb === 'crossed') {
    drawZoomFinger(ctx, -38, 8, 72, 22, 'curved', 'Pulgar');
  } else {
    drawZoomFinger(ctx, -palmW / 2 - 18, 2, 34, 46, 'curved', 'Pulgar');
  }

  drawHandBanner(ctx, 138, spec.banner, '#10b981');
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

      const bgGrad = ctx.createRadialGradient(W / 2, H / 2, 30, W / 2, H / 2, W * 0.72);
      bgGrad.addColorStop(0, '#141922');
      bgGrad.addColorStop(1, '#0b0d10');
      ctx.fillStyle = bgGrad;
      ctx.fillRect(0, 0, W, H);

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

      const cycleDuration = 2.8;
      const progress = (tSec % cycleDuration) / cycleDuration;
      const ease = (1 - Math.cos(progress * Math.PI * 2)) / 2;

      if (phaseRef.current && sign) {
        phaseRef.current.textContent = getPhaseLabel(sign.key, progress);
      }

      if (zoomMode === 'hand') {
        renderHandZoomView(ctx, W, H, sign);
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
          Ejecución LSC
        </span>
      </div>
    </div>
  );
};

export default SignAvatarCanvas;
