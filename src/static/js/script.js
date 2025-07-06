document.addEventListener('DOMContentLoaded', () => {
    // Chat button functionality
    const chatNowBtn = document.getElementById('chatNowBtn');
    if (chatNowBtn) {
        chatNowBtn.addEventListener('click', () => {
            // Open the chat widget
            const dfMessenger = document.querySelector('df-messenger');
            if (dfMessenger) {
                dfMessenger.shadowRoot.querySelector('df-messenger-chat').shadowRoot.querySelector('df-icon-button').click();
            }
        });
    }

    // Explore button functionality
    const exploreBtn = document.getElementById('exploreBtn');
    if (exploreBtn) {
        exploreBtn.addEventListener('click', () => {
            // Smooth scroll to features section
            document.querySelector('.features').scrollIntoView({
                behavior: 'smooth'
            });
        });
    }

    // Animated circles effect
    const circles = document.querySelectorAll('.circle');
    if (circles) {
        // Initial animation
        setTimeout(() => {
            circles.forEach((circle, index) => {
                circle.style.transition = 'transform 1.5s ease-in-out';
                circle.style.transform = 'scale(1.1)';

                // Continuous animation
                setInterval(() => {
                    circle.style.transform = circle.style.transform === 'scale(1.1)' ?
                        'scale(1)' : 'scale(1.1)';
                }, 3000 + (index * 500));
            });
        }, 500);
    }

    // Animate features on scroll
    const featureCards = document.querySelectorAll('.feature-card');
    const observer = new IntersectionObserver((entries) => {
        entries.forEach(entry => {
            if (entry.isIntersecting) {
                entry.target.style.animation = 'fadeInUp 0.8s ease forwards';
                observer.unobserve(entry.target);
            }
        });
    }, { threshold: 0.1 });

    featureCards.forEach(card => {
        card.style.opacity = '0';
        card.style.transform = 'translateY(20px)';
        observer.observe(card);
    });

    // Add CSS for animations
    const style = document.createElement('style');
    style.textContent = `
        @keyframes fadeInUp {
            from {
                opacity: 0;
                transform: translateY(20px);
            }
            to {
                opacity: 1;
                transform: translateY(0);
            }
        }
    `;
    document.head.appendChild(style);
});