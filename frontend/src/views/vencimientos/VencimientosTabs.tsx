import React from 'react';

export type VistaVencimientosTab =
  | 'consolidado'
  | 'personal'
  | 'documentos'
  | 'equipo'
  | 'ambiental'
  | 'insumo';

interface VencimientosTabsProps {
  activa: VistaVencimientosTab;
  onCambiar: (vista: VistaVencimientosTab) => void;
}

const TABS: { id: VistaVencimientosTab; label: string }[] = [
  { id: 'consolidado', label: 'Todos' },
  { id: 'personal', label: 'Personal' },
  { id: 'documentos', label: 'Documentos' },
  { id: 'equipo', label: 'Calibraciones' },
  { id: 'ambiental', label: 'Controles Sanitarios' },
  { id: 'insumo', label: 'Insumos' },
];

export const VencimientosTabs: React.FC<VencimientosTabsProps> = ({ activa, onCambiar }) => (
  <div className="venc-tabs" style={{ flexWrap: 'wrap' }}>
    {TABS.map((tab) => (
      <button
        key={tab.id}
        type="button"
        className={`venc-tab${activa === tab.id ? ' venc-tab--activo' : ''}`}
        onClick={activa === tab.id ? undefined : () => onCambiar(tab.id)}
      >
        {tab.label}
      </button>
    ))}
  </div>
);
