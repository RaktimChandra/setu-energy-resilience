import { useEffect, useRef } from "react";
import maplibregl from "maplibre-gl";
import "maplibre-gl/dist/maplibre-gl.css";
import { MapboxOverlay } from "@deck.gl/mapbox";
import { ArcLayer, ScatterplotLayer } from "@deck.gl/layers";
import { useQuery } from "@tanstack/react-query";
import { api, type Tanker } from "../api";

const LEVEL_RGB: Record<string, [number, number, number]> = {
  nominal: [16, 185, 129],
  watch: [245, 158, 11],
  critical: [239, 68, 68],
};

const JAMNAGAR: [number, number] = [69.85, 22.35];
const STYLE = "https://basemaps.cartocdn.com/gl/dark-matter-gl-style/style.json";

interface Props {
  tankers: Tanker[];
  scores: Record<string, { score: number; level: string }>;
}

export default function TwinMap({ tankers, scores }: Props) {
  const containerRef = useRef<HTMLDivElement>(null);
  const mapRef = useRef<maplibregl.Map | null>(null);
  const overlayRef = useRef<MapboxOverlay | null>(null);

  // Static geo (corridor polygons/chokepoints + refineries) — fetched once.
  const { data: twin } = useQuery({ queryKey: ["twin-geo"], queryFn: api.twin, staleTime: Infinity });

  // Init map once.
  useEffect(() => {
    if (!containerRef.current || mapRef.current) return;
    const map = new maplibregl.Map({
      container: containerRef.current,
      style: STYLE,
      center: [58, 19],
      zoom: 3.1,
      attributionControl: false,
      dragRotate: false,
    });
    map.addControl(new maplibregl.NavigationControl({ showCompass: false }), "bottom-right");
    const overlay = new MapboxOverlay({ interleaved: true, layers: [] });
    map.addControl(overlay as unknown as maplibregl.IControl);
    mapRef.current = map;
    overlayRef.current = overlay;
    return () => { map.remove(); mapRef.current = null; overlayRef.current = null; };
  }, []);

  // Update deck layers when data changes.
  useEffect(() => {
    const overlay = overlayRef.current;
    if (!overlay || !twin) return;

    const corridors = twin.corridors.map((c) => {
      const s = scores[c.id];
      return { ...c, level: s?.level ?? c.level, score: s?.score ?? c.score };
    });

    const layers = [
      // Shipping arcs: chokepoint -> Jamnagar, colored by corridor risk.
      new ArcLayer({
        id: "routes",
        data: corridors,
        getSourcePosition: (c: any) => c.chokepoint,
        getTargetPosition: () => JAMNAGAR,
        getSourceColor: (c: any) => [...(LEVEL_RGB[c.level] ?? LEVEL_RGB.nominal), 200] as any,
        getTargetColor: (c: any) => [...(LEVEL_RGB[c.level] ?? LEVEL_RGB.nominal), 60] as any,
        getWidth: (c: any) => 1.5 + c.india_import_share * 10,
        greatCircle: true,
      }),
      // Chokepoint risk halo.
      new ScatterplotLayer({
        id: "chokepoints",
        data: corridors,
        getPosition: (c: any) => c.chokepoint,
        getRadius: (c: any) => 40000 + c.score * 2200,
        getFillColor: (c: any) => [...(LEVEL_RGB[c.level] ?? LEVEL_RGB.nominal), 45] as any,
        radiusUnits: "meters",
        stroked: true,
        getLineColor: (c: any) => [...(LEVEL_RGB[c.level] ?? LEVEL_RGB.nominal), 220] as any,
        getLineWidth: 1200,
        pickable: true,
      }),
      // Refineries.
      new ScatterplotLayer({
        id: "refineries",
        data: twin.refineries,
        getPosition: (r: any) => [r.lon, r.lat],
        getRadius: (r: any) => 12000 + r.capacity_kbd * 12,
        getFillColor: [56, 189, 248, 210],
        radiusUnits: "meters",
        pickable: true,
      }),
      // Live tankers.
      new ScatterplotLayer({
        id: "tankers",
        data: tankers,
        getPosition: (t: Tanker) => [t.lon, t.lat],
        getRadius: (t: Tanker) => (t.type === "VLCC" ? 16000 : t.type === "Suezmax" ? 12000 : 9000),
        getFillColor: (t: Tanker) => (t.laden ? [245, 158, 11, 230] : [148, 163, 184, 190]),
        radiusUnits: "meters",
        pickable: true,
        updateTriggers: { getPosition: tankers },
      }),
    ];
    overlay.setProps({
      layers,
      getTooltip: ({ object }: any) =>
        object &&
        (object.name
          ? { html: `<b>${object.name}</b><br/>${object.score != null ? "risk " + object.score : (object.operator ?? "")}` }
          : { html: `Tanker ${object.type ?? ""} · ${object.laden ? "laden" : "ballast"}` }),
    });
  }, [twin, tankers, scores]);

  return <div ref={containerRef} className="absolute inset-0 h-full w-full" />;
}
