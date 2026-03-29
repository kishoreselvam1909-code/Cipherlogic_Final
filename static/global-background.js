/**
 * CipherLogic Global 3D Antigravity Particles
 * Optimized for High Visibility in Light Mode
 */

(function () {
    let scene, camera, renderer, particles, geometry, material;
    let mouseX = 0, mouseY = 0;
    let targetX = 0, targetY = 0;
    const count = 2500;

    const darkPalette = [new THREE.Color(0x818cf8), new THREE.Color(0xf97316), new THREE.Color(0xef4444), new THREE.Color(0xffffff)];
    // Intense, high-contrast palette for Light Mode
    const lightPalette = [
        new THREE.Color(0x1e40af), // Deep Blue
        new THREE.Color(0xe11d48), // Bright Rose
        new THREE.Color(0xd97706), // Intense Amber
        new THREE.Color(0x7c3aed), // Vivid Violet
        new THREE.Color(0x0891b2)  // Teal
    ];

    function createCircleTexture() {
        const size = 13;
        const canvas = document.createElement('canvas');
        canvas.width = size;
        canvas.height = size;
        const ctx = canvas.getContext('2d');
        const centerX = size / 2;
        const centerY = size / 2;
        const radius = size / 2;

        const gradient = ctx.createRadialGradient(centerX, centerY, 0, centerX, centerY, radius);
        gradient.addColorStop(0, 'rgba(255, 255, 255, 1)');
        gradient.addColorStop(0.4, 'rgba(255, 255, 255, 0.8)');
        gradient.addColorStop(1, 'rgba(255, 255, 255, 0)');

        ctx.fillStyle = gradient;
        ctx.fillRect(0, 0, size, size);
        return new THREE.CanvasTexture(canvas);
    }

    function updateCSS() {
        let link = document.getElementById('light-theme-link');
        const isLight = document.body.classList.contains('light-mode');
        if (isLight) {
            if (!link) {
                link = document.createElement('link');
                link.id = 'light-theme-link';
                link.rel = 'stylesheet';
                link.href = '/static/light-theme.css';
                document.head.appendChild(link);
            }
        } else if (link) { link.remove(); }
    }

    function init() {
        updateCSS();
        const canvas = document.getElementById('global-canvas');
        if (!canvas) return;

        scene = new THREE.Scene();
        const isLight = document.body.classList.contains('light-mode');
        scene.fog = new THREE.FogExp2(isLight ? 0xFFFFFF : 0x0b0f1a, 0.0008);

        camera = new THREE.PerspectiveCamera(75, window.innerWidth / window.innerHeight, 1, 3000);
        camera.position.z = 1000;

        geometry = new THREE.BufferGeometry();
        const positions = new Float32Array(count * 3);
        const colors = new Float32Array(count * 3);
        const currentPalette = isLight ? lightPalette : darkPalette;

        for (let i = 0; i < count; i++) {
            positions[i * 3] = (Math.random() - 0.5) * 3000;
            positions[i * 3 + 1] = (Math.random() - 0.5) * 3000;
            positions[i * 3 + 2] = (Math.random() - 0.5) * 3000;

            const color = currentPalette[Math.floor(Math.random() * currentPalette.length)];
            colors[i * 3] = color.r;
            colors[i * 3 + 1] = color.g;
            colors[i * 3 + 2] = color.b;
        }

        geometry.setAttribute('position', new THREE.BufferAttribute(positions, 3));
        geometry.setAttribute('color', new THREE.BufferAttribute(colors, 3));

        material = new THREE.PointsMaterial({
            size: 6, // Big particles for both modes
            map: createCircleTexture(),
            vertexColors: true,
            transparent: true,
            opacity: 0.8,
            blending: isLight ? THREE.NormalBlending : THREE.AdditiveBlending,
            depthWrite: false,
            sizeAttenuation: true
        });

        particles = new THREE.Points(geometry, material);
        scene.add(particles);

        renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true });
        renderer.setSize(window.innerWidth, window.innerHeight);
        renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));

        window.addEventListener('mousemove', (e) => {
            mouseX = (e.clientX - window.innerWidth / 2);
            mouseY = (e.clientY - window.innerHeight / 2);
        });

        window.addEventListener('resize', () => {
            camera.aspect = window.innerWidth / window.innerHeight;
            camera.updateProjectionMatrix();
            renderer.setSize(window.innerWidth, window.innerHeight);
        });

        animate();
    }

    function animate() {
        requestAnimationFrame(animate);
        targetX += (mouseX - targetX) * 0.05;
        targetY += (mouseY - targetY) * 0.05;

        particles.rotation.y += 0.0005;
        particles.rotation.x += 0.0002;

        camera.position.x += (targetX - camera.position.x) * 0.02;
        camera.position.y += (-targetY - camera.position.y) * 0.02;
        camera.lookAt(scene.position);

        particles.position.x = -targetX * 0.15;
        particles.position.y = targetY * 0.15;

        renderer.render(scene, camera);
    }

    window.toggleTheme = function () {
        const isLight = document.body.classList.toggle('light-mode');
        localStorage.setItem('theme', isLight ? 'light' : 'dark');
        updateCSS();

        const newPalette = isLight ? lightPalette : darkPalette;
        const colorAttr = geometry.attributes.color.array;

        for (let i = 0; i < count; i++) {
            const color = newPalette[Math.floor(Math.random() * newPalette.length)];
            colorAttr[i * 3] = color.r;
            colorAttr[i * 3 + 1] = color.g;
            colorAttr[i * 3 + 2] = color.b;
        }
        geometry.attributes.color.needsUpdate = true;

        material.opacity = 0.8;
        material.blending = isLight ? THREE.NormalBlending : THREE.AdditiveBlending;
        material.size = 12; // Always big

        scene.fog.color.setHex(isLight ? 0xFFFFFF : 0x0b0f1a);
    };

    if (localStorage.getItem('theme') === 'light') {
        document.body.classList.add('light-mode');
    }

    document.addEventListener('DOMContentLoaded', init);
})();
