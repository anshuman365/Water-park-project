// JavaScript for Water Park Website

document.addEventListener('DOMContentLoaded', function() {
    // Initialize tooltips
    var tooltipTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="tooltip"]'))
    var tooltipList = tooltipTriggerList.map(function (tooltipTriggerEl) {
        return new bootstrap.Tooltip(tooltipTriggerEl)
    });
    
    // Initialize popovers
    var popoverTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="popover"]'))
    var popoverList = popoverTriggerList.map(function (popoverTriggerEl) {
        return new bootstrap.Popover(popoverTriggerEl)
    });
    
    // Smooth scrolling for anchor links
    document.querySelectorAll('a[href^="#"]').forEach(anchor => {
        anchor.addEventListener('click', function (e) {
            e.preventDefault();
            const targetId = this.getAttribute('href');
            if (targetId === '#') return;
            
            const targetElement = document.querySelector(targetId);
            if (targetElement) {
                targetElement.scrollIntoView({
                    behavior: 'smooth'
                });
            }
        });
    });
    
    // Newsletter form validation
    const newsletterForm = document.querySelector('form[action="{{ url_for("main.subscribe") }}"]');
    if (newsletterForm) {
        newsletterForm.addEventListener('submit', function(e) {
            const emailInput = this.querySelector('input[type="email"]');
            if (!emailInput.value || !isValidEmail(emailInput.value)) {
                e.preventDefault();
                alert('Please enter a valid email address.');
                emailInput.focus();
            }
        });
    }
    
    // Contact form validation
    const contactForm = document.querySelector('form[action="{{ url_for("main.contact") }}"]');
    if (contactForm) {
        contactForm.addEventListener('submit', function(e) {
            const nameInput = this.querySelector('input[name="name"]');
            const emailInput = this.querySelector('input[name="email"]');
            const messageInput = this.querySelector('textarea[name="message"]');
            
            if (!nameInput.value.trim()) {
                e.preventDefault();
                alert('Please enter your name.');
                nameInput.focus();
                return;
            }
            
            if (!emailInput.value || !isValidEmail(emailInput.value)) {
                e.preventDefault();
                alert('Please enter a valid email address.');
                emailInput.focus();
                return;
            }
            
            if (!messageInput.value.trim()) {
                e.preventDefault();
                alert('Please enter your message.');
                messageInput.focus();
            }
        });
    }
    
    // Email validation function
    function isValidEmail(email) {
        const re = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
        return re.test(email);
    }
    
    // Countdown timer for special offers (example)
    function updateCountdown() {
        const countdownElement = document.getElementById('offer-countdown');
        if (countdownElement) {
            // Set the date we're counting down to (example: 7 days from now)
            const countDownDate = new Date();
            countDownDate.setDate(countDownDate.getDate() + 7);
            
            // Update the count down every 1 second
            const countdownFunction = setInterval(function() {
                // Get today's date and time
                const now = new Date().getTime();
                
                // Find the distance between now and the count down date
                const distance = countDownDate - now;
                
                // Time calculations for days, hours, minutes and seconds
                const days = Math.floor(distance / (1000 * 60 * 60 * 24));
                const hours = Math.floor((distance % (1000 * 60 * 60 * 24)) / (1000 * 60 * 60));
                const minutes = Math.floor((distance % (1000 * 60 * 60)) / (1000 * 60));
                const seconds = Math.floor((distance % (1000 * 60)) / 1000);
                
                // Display the result
                countdownElement.innerHTML = days + "d " + hours + "h " + minutes + "m " + seconds + "s ";
                
                // If the count down is finished, write some text
                if (distance < 0) {
                    clearInterval(countdownFunction);
                    countdownElement.innerHTML = "OFFER EXPIRED";
                }
            }, 1000);
        }
    }
    
    updateCountdown();
    
    // Animation on scroll
    function animateOnScroll() {
        const elements = document.querySelectorAll('.card, .btn');
        
        elements.forEach(element => {
            const position = element.getBoundingClientRect();
            
            // If element is in viewport
            if(position.top < window.innerHeight && position.bottom >= 0) {
                element.classList.add('fade-in');
            }
        });
    }
    
    // Run animation on scroll
    window.addEventListener('scroll', animateOnScroll);
    // Run once on page load
    animateOnScroll();
});