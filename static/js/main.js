// ===== موعد - سلوك الواجهة =====

// الوضع الليلي
const root = document.documentElement;
document.querySelectorAll('.theme-btn').forEach(btn => {
  btn.addEventListener('click', () => {
    const theme = root.dataset.bsTheme === 'dark' ? 'light' : 'dark';
    root.dataset.bsTheme = theme;
    localStorage.setItem('theme', theme);
  });
});

// انتقال ناعم بين الصفحات
document.querySelectorAll('a[href^="/"]').forEach(link => {
  link.addEventListener('click', e => {
    if (e.ctrlKey || e.metaKey || link.target === '_blank') return;
    e.preventDefault();
    document.body.classList.add('leaving');
    setTimeout(() => location.href = link.href, 200);
  });
});
window.addEventListener('pageshow', () => document.body.classList.remove('leaving'));

// إخفاء الرسائل تلقائيًا
document.querySelectorAll('.flash').forEach(msg => {
  const close = () => { msg.style.opacity = 0; setTimeout(() => msg.remove(), 300); };
  msg.querySelector('button').addEventListener('click', close);
  setTimeout(close, 5000);
});

// إظهار / إخفاء كلمة المرور
document.querySelectorAll('.show-pass').forEach(btn => {
  btn.addEventListener('click', () => {
    const input = document.getElementById(btn.dataset.target);
    input.type = input.type === 'password' ? 'text' : 'password';
  });
});

// صفحة الحجز: تغيير اليوم يعيد تحميل المواعيد المتاحة
const dayInput = document.getElementById('day');
if (dayInput) {
  dayInput.addEventListener('change', () => {
    location.href = location.pathname + '?day=' + dayInput.value;
  });
}
