const CART_STORAGE_KEY = "maxway_cart_v1";

function getCart() {
  try {
    const raw = localStorage.getItem(CART_STORAGE_KEY);
    const parsed = raw ? JSON.parse(raw) : [];
    return Array.isArray(parsed) ? parsed : [];
  } catch (err) {
    return [];
  }
}

function saveCart(cart) {
  localStorage.setItem(CART_STORAGE_KEY, JSON.stringify(cart));
}

function parsePrice(priceText) {
  const digits = String(priceText || "").replace(/[^\d]/g, "");
  return digits ? parseInt(digits, 10) : 0;
}

function formatPrice(amount) {
  return `${Number(amount || 0).toLocaleString("en-US")} UZS`;
}

function getCleanTitle(box) {
  const titleEl = box.querySelector(".box__title");
  if (!titleEl) return "Mahsulot";
  const clone = titleEl.cloneNode(true);
  clone.querySelectorAll("img, svg").forEach((el) => el.remove());
  return clone.textContent.trim();
}

function updateTotals(cart) {
  const totalAmount = cart.reduce((sum, item) => sum + item.price * item.qty, 0);

  const modalCost = document.querySelector(".modal .total .cost");
  if (modalCost) {
    modalCost.innerHTML = `${Number(totalAmount).toLocaleString("en-US")} <span>UZS</span>`;
  }

  const shopSpan = document.querySelector(".shopSpan");
  if (shopSpan) {
    shopSpan.innerHTML = `${Number(totalAmount).toLocaleString("en-US")} <span>UZS</span>`;
  }
}

function renderCart() {
  const cart = getCart();
  const modalRow = document.querySelector(".modal .row");
  if (!modalRow) return;

  if (!cart.length) {
    modalRow.innerHTML = `
      <div class="col-12">
        <p style="padding: 16px 0; text-align: center;">Savat hozircha bo‘sh.</p>
      </div>
    `;
    updateTotals([]);
    return;
  }

  modalRow.innerHTML = cart
    .map(
      (item, idx) => `
      <div class="col-12" data-index="${idx}">
        <div class="item">
          <div class="box">
            <div class="box__img">
              <img class="img" src="${item.img}" alt="${item.title}">
            </div>
            <div class="box__content">
              <div class="box__title">${item.title} (x${item.qty})</div>
              <div class="box__text">${item.text}</div>
              <div class="box__const">
                <div class="box__cost">${formatPrice(item.price * item.qty)}</div>
                <button type="button" class="cart-qty-btn" data-action="minus" data-index="${idx}">-</button>
                <button type="button" class="cart-qty-btn" data-action="plus" data-index="${idx}">+</button>
                <button type="button" class="cart-remove-btn" data-action="remove" data-index="${idx}">✕</button>
              </div>
            </div>
          </div>
        </div>
      </div>
    `
    )
    .join("");

  updateTotals(cart);
}

function addItemToCart(newItem) {
  const cart = getCart();
  const existing = cart.find(
    (item) => item.title === newItem.title && item.price === newItem.price
  );

  if (existing) {
    existing.qty += 1;
  } else {
    cart.push({ ...newItem, qty: 1 });
  }

  saveCart(cart);
  renderCart();
}

document.addEventListener("DOMContentLoaded", () => {
  const buttonMain = document.querySelector("button.main span");
  if (buttonMain) {
    buttonMain.addEventListener("click", () => {
      buttonMain.classList.toggle("show");
      document.querySelector(".main__menu")?.classList.toggle("show");
      document.querySelector("button.main")?.classList.toggle("show");
    });
  }

  const filtbtn = document.querySelectorAll(".filter button");
  const row = document.querySelectorAll(".slide .row");
  const title = document.querySelectorAll(".slide .big__title");
  const sbtn = document.querySelectorAll(".slide__btn");

  filtbtn.forEach((i) => {
    i.addEventListener("click", () => {
      document.querySelector(".filter button.active")?.classList.remove("active");
      i.classList.add("active");
      const link = i.getAttribute("data-id");

      row.forEach((rows) => {
        if (link === "all" || rows.classList.contains(link)) {
          rows.style.display = "flex";
        } else {
          rows.style.display = "none";
        }
      });

      title.forEach((t) => {
        if (link === "all" || t.classList.contains(link)) {
          t.style.display = "block";
        } else {
          t.style.display = "none";
        }
      });

      if (window.innerWidth <= 766) {
        sbtn.forEach((btn) => {
          if (link === "all" || btn.classList.contains(link)) {
            btn.style.display = "block";
          } else {
            btn.style.display = "none";
          }
        });
      }
    });
  });

  sbtn.forEach((btn) => {
    btn.addEventListener("click", () => {
      const b = btn.getAttribute("data-id");
      row.forEach((rows) => {
        if (rows.classList.contains(b)) {
          rows.classList.toggle("open");
        }
      });
    });
  });

  const mobBtn = document.querySelector(".mob__menu--btn");
  const mobBtnAdd = document.querySelector(".mob__menu--btn.add");

  mobBtn?.addEventListener("click", () => {
    document.querySelector("ul.point")?.classList.toggle("ulList");
  });

  mobBtnAdd?.addEventListener("click", () => {
    document.querySelector("ul.addition")?.classList.toggle("ulList");
  });

  // Mahsulot kartasidagi (+) tugmasi orqali savatga qo'shish
  document.querySelectorAll(".box__btn").forEach((btn) => {
    btn.addEventListener("click", (e) => {
      e.preventDefault();
      const box = btn.closest(".box");
      if (!box) return;

      const itemData = {
        id:box.dataset.productId || "",
        title: getCleanTitle(box),
        text: box.querySelector(".box__text")?.textContent.trim() || "",
        price: parsePrice(box.querySelector(".box__cost")?.textContent),
        img: box.querySelector(".box__img img.img")?.getAttribute("src") || "",
      };

      addItemToCart(itemData);
      document.querySelector(".modal")?.classList.add("modalShow");
    });
  });

  // Modal ichida +, - va o'chirish tugmalari
  document.querySelector(".modal .row")?.addEventListener("click", (e) => {
    const actionBtn = e.target.closest("[data-action]");
    if (!actionBtn) return;

    const action = actionBtn.getAttribute("data-action");
    const idx = parseInt(actionBtn.getAttribute("data-index"), 10);
    const cart = getCart();
    if (!cart[idx]) return;

    if (action === "plus") {
      cart[idx].qty += 1;
    } else if (action === "minus") {
      cart[idx].qty -= 1;
      if (cart[idx].qty <= 0) cart.splice(idx, 1);
    } else if (action === "remove") {
      cart.splice(idx, 1);
    }

    saveCart(cart);
    renderCart();
  });

  // "Очистить" tugmasi: 404 bermasdan savatni tozalaydi
  const clearBtn = document.querySelector(".modal .buttons .clear");
  clearBtn?.addEventListener("click", (e) => {
    e.preventDefault();
    saveCart([]);
    renderCart();
  });

  // "Заказать" tugmasi: /order/ sahifasiga o'tkazadi
  const orderBtn = document.querySelector(".modal .buttons .order");
  orderBtn?.addEventListener("click", (e) => {
    e.preventDefault();
    const link = orderBtn.querySelector("a");
    const targetUrl = link ? link.getAttribute("href") : "/order/";
    window.location.href = targetUrl === "order.html" ? "/order/" : targetUrl;
  });

  renderCart();
});

function modal() {
  document.querySelector(".modal")?.classList.toggle("modalShow");
}

document.querySelector(".order")?.addEventListener("click", (e) => {
  e.preventDefault();
  window.location.href = "/order/";
});