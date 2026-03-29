/**
 * CipherLogic Hero Particles
 * A 3D particle background using Three.js
 * Mimics Google Antigravity / modern tech landing pages
 */

(function() {
    'use strict';

    const canvas = document.getElementById('hero-canvas');
    if (!canvas) return;

    let scene, camera, renderer, particles;
    let mouseX = 0, mouseY = 0;
    let targetX = 0, targetY = 0;

    const windowHalfX = window.innerWidth / 2;
    const windowHalfY = window.innerHeight / 2;

    const PARTICLE_COUNT = 1500;
    const BOX_SIZE = 1000;

    const colors = [
        new THREE.Color(0x818cf8), // Blue (Indigo 400)
        new THREE.Color(0xef4444), // Red
        new THREE.Color(0xf97316), // Orange
        new THREE.Color(0xffffff)  // White
    ];

    function createCircleTexture() {
        const size = 64;
        const canvas = document.createElement('canvas');
        canvas.width = size;
        canvas.height = size;
        const ctx = canvas.getContext('2d');

        const centerX = size / 2;
        const centerY = size / 2;
        const radius = size / 2;

        const gradient = ctx.createRadialGradient(centerX, centerY, 0, centerX, centerY, radius);
        gradient.addColorStop(0, 'rgba(255, 255, 255, 1)');
        gradient.addColorStop(0.2, 'rgba(255, 255, 255, 0.8)');
        gradient.addColorStop(0.5, 'rgba(255, 255, 255, 0.3)');
        gradient.addColorStop(1, 'rgba(255, 255, 255, 0)');

        ctx.fillStyle = gradient;
        ctx.fillRect(0, 0, size, size);

        const texture = new THREE.CanvasTexture(canvas);
        return texture;
    }

    function init() {
        scene = new THREE.Scene();
        scene.fog = new THREE.FogExp2(0x0b0f1a, 0.001);

        camera = new THREE.PerspectiveCamera(60, window.innerWidth / window.innerHeight, 1, 3000);
        camera.position.z = 800;

        const geometry = new THREE.BufferGeometry();
        const positions = new Float32Array(PARTICLE_COUNT * 3);
        const colorAttr = new Float32Array(PARTICLE_COUNT * 3);

        for (let i = 0; i < PARTICLE_COUNT; i++) {
            positions[i * 3] = (Math.random() - 0.5) * BOX_SIZE * 2.5;
            positions[i * 3 + 1] = (Math.random() - 0.5) * BOX_SIZE * 2.5;
            positions[i * 3 + 2] = (Math.random() - 0.5) * BOX_SIZE * 2.5;

            const color = colors[Math.floor(Math.random() * colors.length)];
            colorAttr[i * 3] = color.r;
            colorAttr[i * 3 + 1] = color.g;
            colorAttr[i * 3 + 2] = color.b;
        }

        geometry.setAttribute('position', new THREE.BufferAttribute(positions, 3));
        geometry.setAttribute('color', new THREE.BufferAttribute(colorAttr, 3));

        const material = new THREE.PointsMaterial({
            size: 4,
            map: createCircleTexture(),
            vertexColors: true,
            transparent: true,
            opacity: 0.8,
            sizeAttenuation: true,
            blending: THREE.AdditiveBlending,
            depthWrite: false
        });

        particles = new THREE.Points(geometry, material);
        scene.add(particles);

        renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true });
        renderer.setPixelRatio(window.devicePixelRatio);
        renderer.setSize(window.innerWidth, window.innerHeight);
        renderer.setClearColor(0x0b0f1a, 1);

        document.addEventListener('mousemove', onDocumentMouseMove);
        window.addEventListener('resize', onWindowResize);

        animate();
    }

    function onDocumentMouseMove(event) {
        mouseX = (event.clientX - windowHalfX) * 0.05;
        mouseY = (event.clientY - windowHalfY) * 0.05;
    }

    function onWindowResize() {
        camera.aspect = window.innerWidth / window.innerHeight;
        camera.updateProjectionMatrix();
        renderer.setSize(window.innerWidth, window.innerHeight);
    }

    function animate() {
        requestAnimationFrame(animate);

        // Smoothly follow mouse
        targetX += (mouseX - targetX) * 0.05;
        targetY += (mouseY - targetY) * 0.05;

        // Subtle camera movement (Parallax)
        camera.position.x += (targetX - camera.position.x) * 0.05;
        camera.position.y += (-targetY - camera.position.y) * 0.05;
        camera.lookAt(scene.position);

        // Slow float animation for particles
        const time = Date.now() * 0.00005;
        particles.rotation.y = time * 0.5;
        particles.rotation.x = time * 0.2;

        // Drifting effect: particles move slightly based on mouse
        // We can slightly shift the entire particle system
        particles.position.x = -targetX * 0.5;
        particles.position.y = targetY * 0.5;

        renderer.render(scene, camera);
    }

    init();
})();
