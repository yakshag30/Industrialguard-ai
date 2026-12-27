import { Canvas, useFrame } from "@react-three/fiber";
import { OrbitControls } from "@react-three/drei";
import { Component, useEffect, useRef, useState } from "react";

function useReducedMotion() {
  const [reduced, setReduced] = useState(false);
  useEffect(() => {
    const mq = window.matchMedia("(prefers-reduced-motion: reduce)");
    setReduced(mq.matches);
    const listener = () => setReduced(mq.matches);
    mq.addEventListener("change", listener);
    return () => mq.removeEventListener("change", listener);
  }, []);
  return reduced;
}

function MachineModel() {
  const boxRef = useRef();
  const ringRef = useRef();
  const reduced = useReducedMotion();

  useFrame((state, delta) => {
    if (reduced) return;
    if (boxRef.current) {
      boxRef.current.rotation.y += delta * 0.6;
      boxRef.current.rotation.x = Math.sin(state.clock.elapsedTime * 0.6) * 0.2;
    }
    if (ringRef.current) {
      ringRef.current.rotation.z += delta * 0.25;
    }
  });

  return (
    <group>
      {/* Main machine block */}
      <mesh ref={boxRef} position={[0, 0.4, 0]} castShadow scale={0.9}>
        <boxGeometry args={[2, 2, 2]} />
        <meshStandardMaterial color="#0051a5" metalness={0.35} roughness={0.35} />
      </mesh>
      {/* Accent ring around the base */}
      <mesh ref={ringRef} position={[0, -0.65, 0]} rotation={[-Math.PI / 2, 0, 0]}>
        <torusGeometry args={[1.9, 0.05, 12, 64]} />
        <meshStandardMaterial color="#00bcd4" emissive="#00bcd4" emissiveIntensity={0.35} />
      </mesh>
      {/* Ground plane */}
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, -0.7, 0]} receiveShadow>
        <circleGeometry args={[3, 48]} />
        <meshStandardMaterial color="#dbe9f7" />
      </mesh>
    </group>
  );
}

function hasWebGL() {
  try {
    const canvas = document.createElement("canvas");
    return Boolean(
      window.WebGLRenderingContext &&
        (canvas.getContext("webgl2") || canvas.getContext("webgl"))
    );
  } catch {
    return false;
  }
}

class SceneErrorBoundary extends Component {
  constructor(props) {
    super(props);
    this.state = { failed: false };
  }
  static getDerivedStateFromError() {
    return { failed: true };
  }
  render() {
    if (this.state.failed) {
      return this.props.fallback;
    }
    return this.props.children;
  }
}

const Fallback = () => (
  <div className="card empty" role="img" aria-label="3D view unavailable">
    <h3>3D view unavailable</h3>
    <p>This browser or device does not support WebGL. All machine data is still available on the other pages.</p>
  </div>
);

export default function Machine3D() {
  const [supported] = useState(hasWebGL);
  if (!supported) return <Fallback />;

  return (
    <div className="card" style={{ padding: 0, overflow: "hidden" }}>
      <SceneErrorBoundary fallback={<Fallback />}>
        <Canvas
          style={{ width: "100%", height: "420px", background: "linear-gradient(180deg, #eaf4ff 0%, #f7fbff 100%)" }}
          camera={{ position: [0, 1.6, 6], fov: 45 }}
          shadows="basic"
          dpr={[1, 2]}
        >
          <ambientLight intensity={0.7} />
          <directionalLight position={[4, 6, 4]} intensity={1.6} castShadow />
          <pointLight position={[-4, 2, -3]} intensity={0.5} color="#9b59b6" />
          <MachineModel />
          <OrbitControls enablePan={false} minDistance={3.5} maxDistance={12} />
        </Canvas>
      </SceneErrorBoundary>
    </div>
  );
}
