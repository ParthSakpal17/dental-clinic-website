// ==================== DARK MODE THEME SYSTEM ====================

/**
 * Theme Manager - Handles light/dark mode switching
 * Features:
 * - System theme detection
 * - localStorage persistence
 * - Smooth transitions
 * - Icon animations
 */

const ThemeManager = (() => {
  const THEME_KEY = 'dentist-clinic-theme';
  const DARK_THEME = 'dark';
  const LIGHT_THEME = 'light';
  
  // Get stored theme or system preference
  const getInitialTheme = () => {
    // Check localStorage first
    const stored = localStorage.getItem(THEME_KEY);
    if (stored) return stored;
    
    // Check system preference
    if (window.matchMedia && window.matchMedia('(prefers-color-scheme: dark)').matches) {
      return DARK_THEME;
    }
    
    return LIGHT_THEME;
  };
  
  // Apply theme to document
  const applyTheme = (theme) => {
    const html = document.documentElement;
    
    if (theme === DARK_THEME) {
      html.setAttribute('data-theme', DARK_THEME);
    } else {
      html.removeAttribute('data-theme');
    }
    
    // Update localStorage
    localStorage.setItem(THEME_KEY, theme);
  };
  
  // Toggle between themes
  const toggle = () => {
    const html = document.documentElement;
    const currentTheme = html.getAttribute('data-theme') || LIGHT_THEME;
    const newTheme = currentTheme === LIGHT_THEME ? DARK_THEME : LIGHT_THEME;
    applyTheme(newTheme);
  };
  
  // Get current theme
  const getCurrentTheme = () => {
    const html = document.documentElement;
    return html.getAttribute('data-theme') || LIGHT_THEME;
  };
  
  // Listen for system theme changes
  const listenToSystemTheme = () => {
    if (!window.matchMedia) return;
    
    const darkModeQuery = window.matchMedia('(prefers-color-scheme: dark)');
    
    const handleChange = (e) => {
      // Only auto-switch if user hasn't set a preference
      const stored = localStorage.getItem(THEME_KEY);
      if (!stored) {
        const newTheme = e.matches ? DARK_THEME : LIGHT_THEME;
        applyTheme(newTheme);
      }
    };
    
    // Modern browsers
    if (darkModeQuery.addEventListener) {
      darkModeQuery.addEventListener('change', handleChange);
    } else if (darkModeQuery.addListener) {
      // Fallback for older browsers
      darkModeQuery.addListener(handleChange);
    }
  };
  
  // Initialize theme on page load
  const init = () => {
    const theme = getInitialTheme();
    applyTheme(theme);
    listenToSystemTheme();
  };
  
  return {
    init,
    toggle,
    getCurrentTheme,
    applyTheme
  };
})();

// ==================== DOM INITIALIZATION ====================

document.addEventListener('DOMContentLoaded', () => {
  // Initialize theme
  ThemeManager.init();
  
  // Theme toggle button
  const themeToggle = document.getElementById('themeToggle');
  if (themeToggle) {
    themeToggle.addEventListener('click', () => {
      ThemeManager.toggle();
    });
  }
  
  // Mobile menu toggle
  const menuToggle = document.getElementById('menuToggle');
  const navMenu = document.getElementById('navMenu');
  
  if (menuToggle && navMenu) {
    menuToggle.addEventListener('click', () => {
      navMenu.classList.toggle('open');
      menuToggle.setAttribute('aria-expanded', navMenu.classList.contains('open'));
    });
    
    // Close menu when clicking on a link
    const navLinks = navMenu.querySelectorAll('a');
    navLinks.forEach(link => {
      link.addEventListener('click', () => {
        navMenu.classList.remove('open');
        menuToggle.setAttribute('aria-expanded', false);
      });
    });
  }
  
  // Sticky header shadow
  const header = document.getElementById('siteHeader');
  if (header) {
    window.addEventListener('scroll', () => {
      if (window.scrollY > 50) {
        header.classList.add('scrolled');
      } else {
        header.classList.remove('scrolled');
      }
    });
  }
  
  // Back to top button
  const backToTop = document.getElementById('backToTop');
  if (backToTop) {
    window.addEventListener('scroll', () => {
      if (window.scrollY > 300) {
        backToTop.classList.add('visible');
      } else {
        backToTop.classList.remove('visible');
      }
    });
    
    backToTop.addEventListener('click', () => {
      window.scrollTo({ top: 0, behavior: 'smooth' });
    });
  }
  
  // Active nav link on scroll
  const sections = document.querySelectorAll('section[id]');
  const navLinks = document.querySelectorAll('.nav-menu a');
  
  const updateActiveLink = () => {
    let current = '';
    
    sections.forEach(section => {
      const sectionTop = section.offsetTop;
      if (window.scrollY >= sectionTop - 200) {
        current = section.getAttribute('id');
      }
    });
    
    navLinks.forEach(link => {
      link.classList.remove('active');
      if (link.getAttribute('href').slice(1) === current) {
        link.classList.add('active');
      }
    });
  };
  
  window.addEventListener('scroll', updateActiveLink);
  
  // Appointment form handling
  const appointmentForm = document.getElementById('appointmentForm');
  if (appointmentForm) {
    setupAppointmentForm();
  }
  
  // Counter animation
  const counters = document.querySelectorAll('.counter');
  const animateCounters = () => {
    counters.forEach(counter => {
      const target = parseInt(counter.getAttribute('data-target'));
      const suffix = counter.getAttribute('data-suffix') || '';
      const increment = target / 20;
      let current = 0;
      
      const updateCounter = () => {
        current += increment;
        if (current < target) {
          counter.textContent = Math.floor(current) + suffix;
          setTimeout(updateCounter, 50);
        } else {
          counter.textContent = target + suffix;
        }
      };
      
      updateCounter();
    });
  };
  
  // Trigger counter animation when section is visible
  const statsGrid = document.getElementById('statsGrid');
  if (statsGrid) {
    const observer = new IntersectionObserver((entries) => {
      entries.forEach(entry => {
        if (entry.isIntersecting) {
          animateCounters();
          observer.unobserve(entry.target);
        }
      });
    }, { threshold: 0.5 });
    
    observer.observe(statsGrid);
  }
  
  // Testimonial slider
  const testimonialTrack = document.getElementById('testimonialTrack');
  const prevBtn = document.getElementById('prevTestimonial');
  const nextBtn = document.getElementById('nextTestimonial');
  
  if (testimonialTrack && prevBtn && nextBtn) {
    let currentIndex = 0;
    const totalCards = 3;
    
    const updateSlider = () => {
      const offset = -currentIndex * 100;
      testimonialTrack.style.transform = `translateX(${offset}%)`;
    };
    
    prevBtn.addEventListener('click', () => {
      currentIndex = (currentIndex - 1 + totalCards) % totalCards;
      updateSlider();
    });
    
    nextBtn.addEventListener('click', () => {
      currentIndex = (currentIndex + 1) % totalCards;
      updateSlider();
    });
  }
  
  // WhatsApp button setup
  const whatsappFloat = document.getElementById('whatsappFloat');
  if (whatsappFloat) {
    whatsappFloat.href = 'https://wa.me/917039848332?text=Hello%20Vikrant%20Kavitake%20Dental%20Clinic';
  }
});

// ==================== APPOINTMENT FORM HANDLING ====================

function setupAppointmentForm() {
  const form = document.getElementById('appointmentForm');
  const submitBtn = document.getElementById('submitFormBtn');
  const formSuccess = document.getElementById('formSuccess');
  const whatsappConfirmBtn = document.getElementById('whatsappConfirmBtn');
  
  form.addEventListener('submit', async (e) => {
    e.preventDefault();
    
    // Validate form
    if (!validateForm()) return;
    
    // Get form data
    const formData = new FormData(form);
    const data = Object.fromEntries(formData);
    
    try {
      // Show loading state
      submitBtn.disabled = true;
      submitBtn.textContent = 'Submitting...';
      
      // In a real application, you would send this to a server
      // For now, we'll simulate a successful submission
      await new Promise(resolve => setTimeout(resolve, 500));
      
      // Show success message
      showFormSuccess(data);
      
      // Reset form
      form.reset();
      submitBtn.disabled = false;
      submitBtn.textContent = 'Submit Request';
      
    } catch (error) {
      console.error('Form submission error:', error);
      submitBtn.disabled = false;
      submitBtn.textContent = 'Submit Request';
      alert('An error occurred. Please try again.');
    }
  });
  
  // WhatsApp confirmation
  if (whatsappConfirmBtn) {
    whatsappConfirmBtn.addEventListener('click', (e) => {
      e.preventDefault();
      
      const name = document.getElementById('name').value;
      const phone = document.getElementById('phone').value;
      const service = document.getElementById('service').value;
      const date = document.getElementById('date').value;
      
      const message = `Hi Vikrant Kavitake Dental Clinic,%0A%0AI have submitted my appointment request:%0A%0AName: ${name}%0APhone: ${phone}%0AService: ${service}%0APreferred Date: ${date}%0A%0APlease confirm my appointment.`;
      
      window.open(`https://wa.me/917039848332?text=${message}`, '_blank');
    });
  }
}

function validateForm() {
  const name = document.getElementById('name').value.trim();
  const phone = document.getElementById('phone').value.trim();
  const email = document.getElementById('email').value.trim();
  const date = document.getElementById('date').value;
  const service = document.getElementById('service').value;
  
  let isValid = true;
  
  // Clear previous errors
  document.querySelectorAll('.error-message').forEach(el => el.textContent = '');
  
  // Name validation
  if (!name) {
    document.getElementById('errorName').textContent = 'Name is required';
    isValid = false;
  } else if (name.length < 2) {
    document.getElementById('errorName').textContent = 'Name must be at least 2 characters';
    isValid = false;
  }
  
  // Phone validation
  if (!phone) {
    document.getElementById('errorPhone').textContent = 'Phone number is required';
    isValid = false;
  } else if (!/^\d{10}$/.test(phone.replace(/\D/g, ''))) {
    document.getElementById('errorPhone').textContent = 'Please enter a valid 10-digit phone number';
    isValid = false;
  }
  
  // Email validation
  if (!email) {
    document.getElementById('errorEmail').textContent = 'Email is required';
    isValid = false;
  } else if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) {
    document.getElementById('errorEmail').textContent = 'Please enter a valid email';
    isValid = false;
  }
  
  // Date validation
  if (!date) {
    document.getElementById('errorDate').textContent = 'Preferred date is required';
    isValid = false;
  } else {
    const selectedDate = new Date(date);
    const today = new Date();
    today.setHours(0, 0, 0, 0);
    
    if (selectedDate < today) {
      document.getElementById('errorDate').textContent = 'Please select a future date';
      isValid = false;
    }
  }
  
  // Service validation
  if (!service) {
    document.getElementById('errorService').textContent = 'Please select a service';
    isValid = false;
  }
  
  return isValid;
}

function showFormSuccess(data) {
  const formSuccess = document.getElementById('formSuccess');
  const form = document.getElementById('appointmentForm');
  const submitBtn = document.getElementById('submitFormBtn');
  
  // Hide form inputs, show success
  form.style.display = 'none';
  formSuccess.classList.add('active');
  
  // Update success message
  document.getElementById('successTitle').textContent = `Thank you, ${data.name}!`;
  document.getElementById('successMessage').textContent = 'Your appointment request has been received. We will contact you shortly.';
  
  // Reset after 5 seconds
  setTimeout(() => {
    form.style.display = 'grid';
    formSuccess.classList.remove('active');
    form.reset();
  }, 5000);
}

// ==================== SMOOTH SCROLL TO SECTIONS ====================

document.addEventListener('click', (e) => {
  if (e.target.tagName === 'A' && e.target.getAttribute('href').startsWith('#')) {
    const href = e.target.getAttribute('href');
    const target = document.querySelector(href);
    
    if (target) {
      e.preventDefault();
      target.scrollIntoView({ behavior: 'smooth', block: 'start' });
    }
  }
});

// ==================== CONSOLE ANIMATIONS ====================

// Animate console bars
const animateConsoleStats = () => {
  const bars = document.querySelectorAll('.console-bar__fill');
  
  const observer = new IntersectionObserver((entries) => {
    entries.forEach(entry => {
      if (entry.isIntersecting) {
        entry.target.style.width = entry.target.parentElement.parentElement.querySelector('span').textContent;
        observer.unobserve(entry.target);
      }
    });
  }, { threshold: 0.5 });
  
  bars.forEach(bar => observer.observe(bar));
};

if (document.readyState === 'loading') {
  document.addEventListener('DOMContentLoaded', animateConsoleStats);
} else {
  animateConsoleStats();
}
