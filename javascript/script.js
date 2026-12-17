document.addEventListener("DOMContentLoaded", () => {

    const injectAnimationStyles = () => {
        const style = document.createElement('style');
        style.textContent = `
            .package-card, 
            .mvv-card, .card-missao, .card-visao, .card-valores, .about-card, 
            .grid-item, .galeria-item, .grid img, .galeria img {
                transition: transform 0.6s cubic-bezier(0.25, 1, 0.5, 1), 
                            box-shadow 0.4s cubic-bezier(0.25, 1, 0.5, 1), 
                            opacity 0.6s ease, 
                            filter 0.4s ease;
                will-change: transform, opacity;
            }

            .js-hidden {
                opacity: 0;
                transform: translateX(-60px);
            }

            .js-visible {
                opacity: 1;
                transform: translateX(0);
            }

            .grid-item, .galeria-item {
                overflow: hidden;
            }
        `;
        document.head.appendChild(style);
    };

    injectAnimationStyles();

    const elementsToAnimate = document.querySelectorAll(`
        .package-card, 
        .mvv-card, .card-missao, .card-visao, .card-valores, .about-card, 
        .grid-item, .galeria-item
    `);

    elementsToAnimate.forEach(el => el.classList.add('js-hidden'));

    const observerOptions = {
        root: null,
        rootMargin: '0px 0px -50px 0px',
        threshold: 0.15
    };

    const scrollObserver = new IntersectionObserver((entries, observer) => {
        entries.forEach(entry => {
            if (entry.isIntersecting) {
                entry.target.classList.remove('js-hidden');
                entry.target.classList.add('js-visible');
                observer.unobserve(entry.target);
            }
        });
    }, observerOptions);

    elementsToAnimate.forEach(el => scrollObserver.observe(el));

    const packageCards = document.querySelectorAll('.package-card');

    packageCards.forEach(card => {
        const btn = card.querySelector('.btn-default');

        card.addEventListener('mouseenter', () => {
            card.style.transform = 'translateY(-10px)';
            card.style.boxShadow = '0 18px 35px rgba(0, 0, 0, 0.22)';
            if (btn) btn.style.transform = 'scale(1.04)';
        });

        card.addEventListener('mouseleave', () => {
            card.style.transform = 'translateX(0) translateY(0)';
            card.style.boxShadow = 'none';
            if (btn) btn.style.transform = 'scale(1)';
        });
    });

    const mvvCards = document.querySelectorAll(`
        .mvv-card, .card-missao, .card-visao, .card-valores, .about-card
    `);

    mvvCards.forEach(card => {
        card.addEventListener('mouseenter', () => {
            card.style.transform = 'translateY(-8px) scale(1.02)';
            card.style.boxShadow = '0 14px 28px rgba(0, 0, 0, 0.15)';
        });

        card.addEventListener('mouseleave', () => {
            card.style.transform = 'translateX(0) translateY(0) scale(1)';
            card.style.boxShadow = 'none';
        });
    });

    const gridImages = document.querySelectorAll(`
        .grid img, .galeria img, .grid-item img, .galeria-item img
    `);

    gridImages.forEach(img => {
        img.addEventListener('mouseenter', () => {
            img.style.transform = 'scale(1.08)';
            img.style.filter = 'brightness(1.08)';
        });

        img.addEventListener('mouseleave', () => {
            img.style.transform = 'scale(1)';
            img.style.filter = 'brightness(1)';
        });
    });

});
