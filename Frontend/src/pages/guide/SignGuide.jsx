import React, { useMemo, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  Play,
  Pause,
  RotateCcw,
  Volume2,
  Search,
  Hand,
  User,
  ArrowRight,
  BookOpen,
} from 'lucide-react';
import SignAvatarCanvas from '../../components/SignAvatar/SignAvatarCanvas';
import {
  LSC_SIGN_CATALOG,
  LSC_SIGN_BY_KEY,
  SIGN_CATEGORIES,
  QUICK_ACCESS_KEYS,
} from '../../data/lscSignCatalog';
import './SignGuide.css';

const SPEEDS = [
  { value: 0.5, label: '0.5x' },
  { value: 1.0, label: '1.0x' },
  { value: 1.5, label: '1.5x' },
];

const SignGuide = () => {
  const [selectedKey, setSelectedKey] = useState('HOLA');
  const [zoomMode, setZoomMode] = useState('body');
  const [isPlaying, setIsPlaying] = useState(true);
  const [speed, setSpeed] = useState(1.0);
  const [resetSignal, setResetSignal] = useState(0);
  const [category, setCategory] = useState('all');
  const [searchQuery, setSearchQuery] = useState('');

  const currentSign = LSC_SIGN_BY_KEY[selectedKey] || LSC_SIGN_CATALOG[0];

  const handleSelectSign = (key) => {
    const target = LSC_SIGN_BY_KEY[key];
    if (!target) return;
    setSelectedKey(key);
    setZoomMode(target.defaultZoom);
    setResetSignal((n) => n + 1);
  };

  const handleSpeak = () => {
    if (!('speechSynthesis' in window) || !currentSign) return;
    window.speechSynthesis.cancel();
    const utter = new SpeechSynthesisUtterance(currentSign.label);
    utter.lang = 'es-CO';
    utter.rate = 0.95;
    window.speechSynthesis.speak(utter);
  };

  const filteredSigns = useMemo(() => {
    const q = searchQuery.trim().toLowerCase();
    return LSC_SIGN_CATALOG.filter((sign) => {
      if (category !== 'all' && sign.category !== category) return false;
      if (!q) return true;
      return (
        sign.label.toLowerCase().includes(q) ||
        sign.key.toLowerCase().includes(q)
      );
    });
  }, [category, searchQuery]);

  return (
    <div className="guide-page">
      <div className="guide-wrapper">
        {/* Encabezado de sección */}
        <section className="guide-header">
          <div>
            <div className="guide-eyebrow">
              <BookOpen size={15} />
              <span>Catálogo del modelo · 55 clases LSC</span>
            </div>
            <h1 className="guide-title">Guía Animada de Señas Colombianas</h1>
            <p className="guide-subtitle">
              Selecciona cualquier letra o palabra del dataset para observar su postura, trayectoria
              y configuración de dedos antes de probarla frente a la cámara.
            </p>
          </div>
          <Link to="/translation" className="guide-practice-btn">
            <span>Practicar con cámara</span>
            <ArrowRight size={17} />
          </Link>
        </section>

        {/* Barra de acceso rápido */}
        <section className="quick-bar" aria-label="Señas frecuentes">
          <span className="quick-bar-label">Acceso rápido:</span>
          <div className="quick-pills">
            {QUICK_ACCESS_KEYS.map((key) => {
              const item = LSC_SIGN_BY_KEY[key];
              if (!item) return null;
              return (
                <button
                  key={key}
                  type="button"
                  onClick={() => handleSelectSign(key)}
                  className={`quick-pill ${selectedKey === key ? 'active' : ''}`}
                >
                  {item.label}
                </button>
              );
            })}
          </div>
        </section>

        {/* Contenido principal de dos columnas */}
        <div className="guide-grid">
          {/* Columna izquierda: Avatar + Controles + Ficha biomecánica */}
          <section className="guide-stage-panel">
            <div className="panel-topbar">
              <div>
                <h2 className="panel-heading">{currentSign.label}</h2>
                <span className="panel-meta">
                  Clase <code>{currentSign.key}</code> ·{' '}
                  {currentSign.category === 'abecedario' ? 'Dactilología' : 'Seña dinámica'}
                </span>
              </div>

              <div className="segmented-control" role="group" aria-label="Modo de vista">
                <button
                  type="button"
                  onClick={() => setZoomMode('body')}
                  className={`seg-btn ${zoomMode === 'body' ? 'active' : ''}`}
                >
                  <User size={15} />
                  <span>Cuerpo</span>
                </button>
                <button
                  type="button"
                  onClick={() => setZoomMode('hand')}
                  className={`seg-btn ${zoomMode === 'hand' ? 'active' : ''}`}
                >
                  <Hand size={15} />
                  <span>Zoom a mano</span>
                </button>
              </div>
            </div>

            <SignAvatarCanvas
              sign={currentSign}
              zoomMode={zoomMode}
              isPlaying={isPlaying}
              speed={speed}
              resetSignal={resetSignal}
            />

            {/* Controles de reproducción */}
            <div className="playback-bar">
              <div className="playback-actions">
                <button
                  type="button"
                  onClick={() => setIsPlaying((prev) => !prev)}
                  className="ctrl-btn primary"
                >
                  {isPlaying ? <Pause size={16} /> : <Play size={16} />}
                  <span>{isPlaying ? 'Pausar' : 'Reanudar'}</span>
                </button>
                <button
                  type="button"
                  onClick={() => setResetSignal((n) => n + 1)}
                  className="ctrl-btn"
                >
                  <RotateCcw size={15} />
                  <span>Reiniciar</span>
                </button>
                <button
                  type="button"
                  onClick={handleSpeak}
                  className="ctrl-btn"
                  title="Escuchar pronunciación en español"
                >
                  <Volume2 size={15} />
                  <span>Voz</span>
                </button>
              </div>

              <div className="speed-group" role="group" aria-label="Velocidad de animación">
                <span className="speed-label">Velocidad:</span>
                {SPEEDS.map((s) => (
                  <button
                    key={s.value}
                    type="button"
                    onClick={() => setSpeed(s.value)}
                    className={`speed-btn ${speed === s.value ? 'active' : ''}`}
                  >
                    {s.label}
                  </button>
                ))}
              </div>
            </div>

            {/* Ficha biomecánica */}
            <div className="biomech-grid">
              <article className="biomech-card">
                <h3>Configuración de mano</h3>
                <p>{currentSign.handshape}</p>
              </article>
              <article className="biomech-card">
                <h3>Ubicación espacial</h3>
                <p>{currentSign.location}</p>
              </article>
              <article className="biomech-card">
                <h3>Movimiento</h3>
                <p>{currentSign.movement}</p>
              </article>
              <article className="biomech-card tip-card">
                <h3>Recomendación para la cámara</h3>
                <p>{currentSign.tip}</p>
              </article>
            </div>
          </section>

          {/* Columna derecha: Catálogo interactivo de las 55 señas */}
          <aside className="guide-catalog-panel" aria-label="Catálogo completo de señas">
            <div className="catalog-header">
              <h2>Catálogo del dataset</h2>
              <span className="catalog-count">{filteredSigns.length} señas</span>
            </div>

            <div className="search-box">
              <Search size={16} className="search-icon" />
              <input
                type="text"
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                placeholder="Buscar letra o palabra (ej. M, Hola, Tardes)..."
                aria-label="Buscar seña en el catálogo"
              />
            </div>

            <div className="category-tabs" role="tablist">
              {SIGN_CATEGORIES.map((cat) => (
                <button
                  key={cat.id}
                  type="button"
                  role="tab"
                  aria-selected={category === cat.id}
                  onClick={() => setCategory(cat.id)}
                  className={`cat-tab ${category === cat.id ? 'active' : ''}`}
                >
                  {cat.label}
                </button>
              ))}
            </div>

            <div className="catalog-list">
              {filteredSigns.length === 0 ? (
                <p className="catalog-empty">No se encontraron señas con ese filtro.</p>
              ) : (
                filteredSigns.map((sign) => (
                  <button
                    key={sign.key}
                    type="button"
                    onClick={() => handleSelectSign(sign.key)}
                    className={`catalog-item ${selectedKey === sign.key ? 'active' : ''}`}
                  >
                    <span className="catalog-item-label">{sign.label}</span>
                    <span className="catalog-item-id">#{sign.id}</span>
                  </button>
                ))
              )}
            </div>
          </aside>
        </div>
      </div>
    </div>
  );
};

export default SignGuide;
