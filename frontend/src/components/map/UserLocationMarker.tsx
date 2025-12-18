import { useEffect, useState } from 'react';
import mapboxgl from 'mapbox-gl';
import type { Location } from '../../types';

interface UserLocationMarkerProps {
    map: mapboxgl.Map;
    location: Location;
    accuracy?: number;
    heading?: number;
}

export function UserLocationMarker({ map, location, accuracy, heading }: UserLocationMarkerProps) {
    const [marker, setMarker] = useState<mapboxgl.Marker | null>(null);

    useEffect(() => {
        if (!map) return;

        // Create custom marker element
        const el = document.createElement('div');
        el.className = 'user-location-marker';
        el.innerHTML = `
      <div class="accuracy-circle"></div>
      <div class="location-dot">
        <div class="heading-indicator" style="transform: rotate(${heading || 0}deg)"></div>
      </div>
    `;
        el.style.cssText = `
      position: relative;
      width: 80px;
      height: 80px;
      display: flex;
      align-items: center;
      justify-content: center;
    `;

        // Add styles dynamically
        const style = document.createElement('style');
        style.textContent = `
      .accuracy-circle {
        position: absolute;
        width: ${Math.min(accuracy || 20, 100)}px;
        height: ${Math.min(accuracy || 20, 100)}px;
        background: rgba(59, 130, 246, 0.15);
        border: 2px solid rgba(59, 130, 246, 0.3);
        border-radius: 50%;
      }
      .location-dot {
        position: relative;
        width: 20px;
        height: 20px;
        background: #3b82f6;
        border: 3px solid white;
        border-radius: 50%;
        box-shadow: 0 2px 8px rgba(59, 130, 246, 0.5);
      }
      .heading-indicator {
        position: absolute;
        top: -8px;
        left: 50%;
        transform: translateX(-50%);
        width: 0;
        height: 0;
        border-left: 6px solid transparent;
        border-right: 6px solid transparent;
        border-bottom: 10px solid #3b82f6;
      }
    `;
        document.head.appendChild(style);

        const newMarker = new mapboxgl.Marker({ element: el })
            .setLngLat([location.lng, location.lat])
            .addTo(map);

        setMarker(newMarker);

        return () => {
            newMarker.remove();
            style.remove();
        };
    }, [map]);

    // Update marker position
    useEffect(() => {
        if (marker && location) {
            marker.setLngLat([location.lng, location.lat]);
        }
    }, [marker, location.lat, location.lng]);

    return null;
}
