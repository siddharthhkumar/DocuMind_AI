"use client";

/**
 * Client-side wrapper for 3D scene components.
 * The `ssr: false` constraint with next/dynamic requires a Client Component.
 */

import dynamic from "next/dynamic";
import { Suspense } from "react";

const HeroScene = dynamic(() => import("@/components/three/HeroScene"), {
  ssr: false,
  loading: () => null,
});

const FloatingDocs = dynamic(() => import("@/components/three/FloatingDocs"), {
  ssr: false,
  loading: () => null,
});

export function HeroSceneClient() {
  return (
    <Suspense fallback={null}>
      <HeroScene />
    </Suspense>
  );
}

export function FloatingDocsClient() {
  return (
    <Suspense fallback={null}>
      <FloatingDocs />
    </Suspense>
  );
}
