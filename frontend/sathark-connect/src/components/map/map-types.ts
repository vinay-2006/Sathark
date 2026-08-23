export interface MapPoint {
  id: string;
  lat: number;
  lng: number;
  title: string;
  reference: string;
  category: string;
  priority: "LOW" | "MEDIUM" | "HIGH" | "CRITICAL";
  status: string;
  isEmergency: boolean;
  address: string;
  type?: "complaint" | "incident";
  complaintCount?: number;
  createdAt?: string;
  incidentId?: string;
}

export interface GeoMapProps {
  points?: MapPoint[];
  center?: [number, number];
  zoom?: number;
  heatmap?: boolean;
  picker?: boolean;
  value?: { lat: number; lng: number } | null;
  onPick?: (coords: { lat: number; lng: number }) => void;
  className?: string;
  height?: number;
}