"use client";

import { useRef } from "react";
import { Canvas, useFrame } from "@react-three/fiber";
import { RoundedBox, Text } from "@react-three/drei";
import * as THREE from "three";

interface FloatingDocProps {
  position: [number, number, number];
  rotation: [number, number, number];
  color: string;
  label: string;
  speed: number;
  amplitude: number;
}

function FloatingDoc({ position, rotation, color, label, speed, amplitude }: FloatingDocProps) {
  const ref = useRef<THREE.Group>(null);
  const baseY = position[1];

  useFrame(({ clock }) => {
    if (ref.current) {
      ref.current.position.y = baseY + Math.sin(clock.getElapsedTime() * speed) * amplitude;
      ref.current.rotation.y = rotation[1] + Math.sin(clock.getElapsedTime() * 0.5) * 0.1;
    }
  });

  return (
    <group ref={ref} position={position} rotation={rotation}>
      <RoundedBox args={[1.2, 1.6, 0.05]} radius={0.05} smoothness={4}>
        <meshStandardMaterial
          color={color}
          metalness={0.3}
          roughness={0.2}
          transparent
          opacity={0.85}
        />
      </RoundedBox>
      {/* Document lines */}
      {[0.4, 0.2, 0, -0.2, -0.4].map((y, i) => (
        <mesh key={i} position={[0, y, 0.03]}>
          <boxGeometry args={[0.7 - i * 0.05, 0.04, 0.01]} />
          <meshStandardMaterial color="white" transparent opacity={0.4} />
        </mesh>
      ))}
    </group>
  );
}

export default function FloatingDocs() {
  const docs = [
    { position: [-3.5, 0.5, -1] as [number, number, number], rotation: [0.1, 0.3, -0.1] as [number, number, number], color: "#6366f1", label: "PDF", speed: 0.8, amplitude: 0.3 },
    { position: [3.5, -0.3, -1] as [number, number, number], rotation: [-0.1, -0.3, 0.1] as [number, number, number], color: "#ec4899", label: "DOCX", speed: 1.1, amplitude: 0.25 },
    { position: [0, 3.5, -2] as [number, number, number], rotation: [0.2, 0, 0.05] as [number, number, number], color: "#06b6d4", label: "TXT", speed: 0.7, amplitude: 0.35 },
  ];

  return (
    <div className="absolute inset-0 pointer-events-none">
      <Canvas
        camera={{ position: [0, 0, 8], fov: 60 }}
        gl={{ antialias: true, alpha: true }}
        style={{ background: "transparent" }}
      >
        <ambientLight intensity={0.6} />
        <pointLight position={[5, 5, 5]} intensity={1} color="#fff" />
        {docs.map((doc, i) => (
          <FloatingDoc key={i} {...doc} />
        ))}
      </Canvas>
    </div>
  );
}
