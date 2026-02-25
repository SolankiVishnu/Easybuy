/* ====================================
   EASYBUY - MAIN JAVASCRIPT
   ==================================== */

// ─── UTILITY ───────────────────────────
const $ = (s, ctx = document) => ctx.querySelector(s);
const $$ = (s, ctx = document) => [...ctx.querySelectorAll(s)];
const getCookie = name => document.cookie.split(';').map(c => c.trim()).find(c => c.startsWith(name + '='))?.split('=')[1] || '';

function showToast(msg, type = 'success', duration = 3000) {
  const existing = $('.toast');
  if (existing) existing.remove();
  const toast = document.createElement('div');
  toast.className = `toast ${type}`;
  const icons = { success: 'check-circle', error: 'exclamation-circle', warning: 'exclamation-triangle', info: 'info-circle' };
  toast.innerHTML = `<i class="fas fa-${icons[type] || 'info-circle'}"></i><span>${msg}</span>`;
  document.body.appendChild(toast);
  setTimeout(() => { toast.style.opacity = '0'; toast.style.transform = 'translateX(100px)'; toast.style.transition = 'all 0.3s'; setTimeout(() => toast.remove(), 300); }, duration);
}

// Auto-dismiss alerts
document.querySelectorAll('.alert').forEach(alert => {
  setTimeout(() => { alert.style.opacity = '0'; alert.style.transform = 'translateX(100px)'; alert.style.transition = 'all 0.3s'; setTimeout(() => alert.remove(), 300); }, 4000);
});

// ─── MOBILE SIDEBAR ────────────────────
const mobileSidebar = document.getElementById('mobileSidebar');
const overlay = document.getElementById('overlay');

document.getElementById('mobileMenuBtn')?.addEventListener('click', () => {
  mobileSidebar.classList.add('open');
  overlay.classList.add('active');
  document.body.style.overflow = 'hidden';
});

function closeSidebar() {
  mobileSidebar?.classList.remove('open');
  overlay?.classList.remove('active');
  document.body.style.overflow = '';
}

// ─── LIVE SEARCH ───────────────────────
let searchTimeout;
const searchInput = document.getElementById('searchInput');
const suggestionsBox = document.getElementById('searchSuggestions');

if (searchInput) {
  searchInput.addEventListener('input', (e) => {
    clearTimeout(searchTimeout);
    const q = e.target.value.trim();
    if (q.length < 2) { suggestionsBox.classList.remove('active'); return; }
    searchTimeout = setTimeout(async () => {
      try {
        const res = await fetch(`/products/live-search/?q=${encodeURIComponent(q)}`);
        const data = await res.json();
        if (data.results.length === 0) { suggestionsBox.classList.remove('active'); return; }
        suggestionsBox.innerHTML = data.results.map(p => `
          <a href="/products/${p.slug}/" class="suggestion-item">
            <img src="${p.image || '/static/images/no-image.png'}" alt="${p.name}" loading="lazy">
            <div class="suggestion-info">
              <div class="s-name">${p.name}</div>
              <div class="s-price">₹${parseFloat(p.price).toLocaleString('en-IN')}</div>
            </div>
          </a>`).join('');
        suggestionsBox.classList.add('active');
      } catch(e) {}
    }, 300);
  });

  document.addEventListener('click', (e) => {
    if (!e.target.closest('.navbar-search')) suggestionsBox.classList.remove('active');
  });
}

// ─── ADD TO CART ───────────────────────
async function addToCart(productId, quantity = 1, variantId = null) {
  const btn = document.querySelector(`[data-product-id="${productId}"]`);
  if (btn) { btn.disabled = true; btn.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Adding...'; }
  
  try {
    const formData = new FormData();
    formData.append('product_id', productId);
    formData.append('quantity', quantity);
    if (variantId) formData.append('variant_id', variantId);
    formData.append('csrfmiddlewaretoken', getCookie('csrftoken'));

    const res = await fetch('/cart/add/', { method: 'POST', body: formData });
    const data = await res.json();
    
    if (data.success) {
      showToast(data.message, 'success');
      // Update cart count badge
      const cartBadge = document.querySelector('.cart-badge');
      if (cartBadge) {
        cartBadge.textContent = data.cart_count;
      } else {
        const cartBtn = document.querySelector('.nav-cart-btn');
        if (cartBtn) {
          const badge = document.createElement('span');
          badge.className = 'cart-badge';
          badge.textContent = data.cart_count;
          cartBtn.style.position = 'relative';
          cartBtn.insertBefore(badge, cartBtn.firstChild);
        }
      }
      if (btn) { btn.innerHTML = '<i class="fas fa-check"></i> Added!'; btn.style.background = '#10b981'; }
      setTimeout(() => {
        if (btn) { btn.disabled = false; btn.innerHTML = '<i class="fas fa-cart-plus"></i> Add to Cart'; btn.style.background = ''; }
      }, 2000);
    }
  } catch(e) {
    showToast('Failed to add to cart. Please try again.', 'error');
    if (btn) { btn.disabled = false; btn.innerHTML = '<i class="fas fa-cart-plus"></i> Add to Cart'; }
  }
}

// ─── WISHLIST TOGGLE ───────────────────
async function toggleWishlist(productId, btn) {
  try {
    const formData = new FormData();
    formData.append('csrfmiddlewaretoken', getCookie('csrftoken'));
    const res = await fetch(`/products/wishlist/toggle/${productId}/`, {
      method: 'POST',
      headers: { 'X-Requested-With': 'XMLHttpRequest' },
      body: formData,
    });
    const data = await res.json();
    if (data.in_wishlist) {
      btn.classList.add('active');
      btn.querySelector('i')?.classList.replace('far', 'fas');
    } else {
      btn.classList.remove('active');
      btn.querySelector('i')?.classList.replace('fas', 'far');
    }
    showToast(data.message, 'success');
  } catch(e) {
    window.location.href = '/accounts/login/';
  }
}

// ─── HERO CAROUSEL ─────────────────────
function initCarousel() {
  const slides = $$('.hero-slide');
  const dots = $$('.hero-dot');
  if (!slides.length) return;
  let current = 0;

  function goTo(n) {
    slides[current].classList.remove('active');
    dots[current]?.classList.remove('active');
    current = (n + slides.length) % slides.length;
    slides[current].classList.add('active');
    dots[current]?.classList.add('active');
  }

  dots.forEach((dot, i) => dot.addEventListener('click', () => goTo(i)));
  const interval = setInterval(() => goTo(current + 1), 4000);

  // Pause on hover
  const carousel = $('.hero-carousel');
  carousel?.addEventListener('mouseenter', () => clearInterval(interval));
}

// ─── CART QUANTITY UPDATE ──────────────
function updateCartItem(itemId, action) {
  const formData = new FormData();
  formData.append('item_id', itemId);
  formData.append('action', action);
  formData.append('csrfmiddlewaretoken', getCookie('csrftoken'));

  fetch('/cart/update/', { method: 'POST', body: formData })
    .then(r => r.json())
    .then(data => {
      if (data.removed) {
        const row = document.getElementById(`cart-item-${itemId}`);
        if (row) { row.style.opacity = '0'; setTimeout(() => { row.remove(); updateCartSummary(data); }, 300); }
        showToast('Item removed from cart', 'info');
      } else if (data.success) {
        const qtyEl = document.getElementById(`qty-${itemId}`);
        if (qtyEl) qtyEl.textContent = data.quantity;
        const totalEl = document.getElementById(`item-total-${itemId}`);
        if (totalEl) totalEl.textContent = `₹${parseFloat(data.item_total).toLocaleString('en-IN')}`;
        updateCartSummary(data);
      }
    })
    .catch(() => showToast('Error updating cart', 'error'));
}

function updateCartSummary(data) {
  if (data.subtotal !== undefined) {
    const subtotalEl = document.getElementById('cart-subtotal');
    if (subtotalEl) subtotalEl.textContent = `₹${parseFloat(data.subtotal).toLocaleString('en-IN')}`;
  }
  const badge = document.querySelector('.cart-badge');
  if (badge && data.cart_count !== undefined) badge.textContent = data.cart_count;
}

// ─── COUPON ────────────────────────────
function applyCoupon() {
  const code = document.getElementById('couponInput')?.value.trim();
  if (!code) return;
  const formData = new FormData();
  formData.append('code', code);
  formData.append('csrfmiddlewaretoken', getCookie('csrftoken'));
  
  fetch('/cart/apply-coupon/', { method: 'POST', body: formData })
    .then(r => r.json())
    .then(data => {
      showToast(data.message, data.success ? 'success' : 'error');
      if (data.success) setTimeout(() => location.reload(), 1000);
    });
}

// ─── STAR RATING INPUT ─────────────────
$$('.star-rating-input .star').forEach((star, i, stars) => {
  star.addEventListener('click', () => {
    const val = i + 1;
    const input = document.getElementById('ratingValue');
    if (input) input.value = val;
    stars.forEach((s, j) => s.classList.toggle('active', j <= i));
  });
});

// ─── LAZY IMAGES ───────────────────────
if ('IntersectionObserver' in window) {
  const lazyObserver = new IntersectionObserver(entries => {
    entries.forEach(e => {
      if (e.isIntersecting) {
        const img = e.target;
        if (img.dataset.src) { img.src = img.dataset.src; img.removeAttribute('data-src'); }
        lazyObserver.unobserve(img);
      }
    });
  }, { rootMargin: '200px' });
  $$('img[data-src]').forEach(img => lazyObserver.observe(img));
}

// ─── PRODUCT IMAGE GALLERY ─────────────
function changeMainImage(src, thumb) {
  const main = document.getElementById('mainImage');
  if (main) { main.style.opacity = '0.5'; setTimeout(() => { main.src = src; main.style.opacity = '1'; }, 150); }
  $$('.thumb-img').forEach(t => t.classList.remove('active'));
  thumb?.classList.add('active');
}

// ─── INIT ──────────────────────────────
document.addEventListener('DOMContentLoaded', () => {
  initCarousel();
});
