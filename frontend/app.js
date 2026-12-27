
const API_BASE_URL = "http://localhost:8000";

// DOM elements
const sessionButton = document.getElementById("start-session-btn");
const chatForm = document.getElementById("chat-form");
const messageInput = document.getElementById("message-input");
const sendButton = document.getElementById("send-btn");

const chatMessages = document.getElementById("chat-messages");
const cartItems = document.getElementById("cart-items");
const cartCount = document.getElementById("cart-count");
const cartTotal = document.getElementById("cart-total");

const connectionStatus = document.getElementById("connection-status");
const statusText = document.getElementById("status-text");


// Session state
let accessToken = sessionStorage.getItem("twiggy_token");
let conversationId = sessionStorage.getItem("twiggy_conversation_id");


// API helper
async function apiRequest(endpoint, options = {}) {

    const headers = {
        "Content-Type": "application/json",
        ...(options.headers || {})
    };

    if (accessToken) {
        headers["Authorization"] = `Bearer ${accessToken}`;
    }

    const response = await fetch(
        `${API_BASE_URL}${endpoint}`,
        {
            ...options,
            headers
        }
    );

    const data = await response.json().catch(() => ({}));

    if (!response.ok) {
        throw new Error(
            data.error ||
            data.detail ||
            "Something went wrong. Please try again."
        );
    }

    return data;
}


// Update connection status
function updateConnectionStatus(connected) {

    if (connected) {
        connectionStatus.classList.add("connected");
        statusText.textContent = "Connected";
    } else {
        connectionStatus.classList.remove("connected");
        statusText.textContent = "Not connected";
    }
}


// Display chat message
function addMessage(message, sender) {

    const messageElement = document.createElement("div");

    messageElement.className =
        sender === "user"
            ? "message user-message"
            : "message assistant-message";

    const avatar = document.createElement("div");
    avatar.className = "avatar";
    avatar.textContent = sender === "user" ? "👤" : "🍃";

    const content = document.createElement("div");
    content.className = "message-content";

    const paragraph = document.createElement("p");
    paragraph.textContent = message;

    content.appendChild(paragraph);
    messageElement.appendChild(avatar);
    messageElement.appendChild(content);

    chatMessages.appendChild(messageElement);

    chatMessages.scrollTop = chatMessages.scrollHeight;
}


// Create a new user session
async function startSession() {

    const diet = document.getElementById("diet").value;
    const city = document.getElementById("city").value.trim();
    const budget = Number(document.getElementById("budget").value);

    if (!city || !Number.isFinite(budget) || budget <= 0) {
        alert("Please enter a valid city and budget.");
        return;
    }

    sessionButton.disabled = true;
    sessionButton.textContent = "Creating session...";

    try {

        const data = await apiRequest(
            "/api/eval/token",
            {
                method: "POST",
                body: JSON.stringify({
                    diet: diet,
                    allergens: [],
                    city: city,
                    budget: budget
                })
            }
        );

        // Support either token or access response format
        accessToken = data.token || data.access;

        if (!accessToken) {
            throw new Error("Authentication token was not returned.");
        }

        sessionStorage.setItem("twiggy_token", accessToken);

        conversationId = null;
        sessionStorage.removeItem("twiggy_conversation_id");

        updateConnectionStatus(true);

        addMessage(
            `Your session is ready! I'll help you find food in ${city}. Your budget is ₹${budget}. What would you like to eat?`,
            "assistant"
        );

        await loadCart();

    } catch (error) {

        console.error("Session error:", error);
        alert(error.message);

    } finally {

        sessionButton.disabled = false;
        sessionButton.textContent = "Start Session";
    }
}


// Send a message to the AI agent
async function sendMessage(message) {

    if (!accessToken) {
        alert("Please start your session first.");
        return;
    }

    addMessage(message, "user");

    sendButton.disabled = true;
    sendButton.textContent = "Sending...";

    try {

        const payload = {
            message: message
        };

        if (conversationId) {
            payload.conversation_id = conversationId;
        }

        const data = await apiRequest(
            "/api/chat/",
            {
                method: "POST",
                body: JSON.stringify(payload)
            }
        );

        conversationId = data.conversation_id;

        sessionStorage.setItem(
            "twiggy_conversation_id",
            conversationId
        );

        addMessage(data.reply, "assistant");

        // Refresh cart after the assistant responds
        await loadCart();

    } catch (error) {

        console.error("Chat error:", error);

        addMessage(
            `Sorry, I encountered an error: ${error.message}`,
            "assistant"
        );

    } finally {

        sendButton.disabled = false;
        sendButton.textContent = "Send";
        messageInput.focus();
    }
}


// Load the user's cart
async function loadCart() {

    if (!accessToken) {
        return;
    }

    try {

        const data = await apiRequest("/api/cart/");

        const cart = data.cart || data;
        const items = cart.items || [];

        cartItems.innerHTML = "";

        let totalQuantity = 0;
        let calculatedTotal = 0;

        if (items.length === 0) {

            cartItems.innerHTML = `
                <div class="empty-cart">
                    <span>🛒</span>
                    <p>Your cart is empty</p>
                    <small>Ask Genie to add something delicious!</small>
                </div>
            `;

        } else {

            items.forEach(item => {

                const quantity = Number(item.quantity || 0);
                const price = Number(item.dish_price || 0);

                totalQuantity += quantity;
                calculatedTotal += price * quantity;

                const itemElement = document.createElement("div");
                itemElement.className = "cart-item";

                const name = document.createElement("p");
                name.textContent = item.dish_name || "Food item";

                const details = document.createElement("small");
                details.textContent =
                    `${quantity} × ₹${price.toFixed(2)}`;

                itemElement.appendChild(name);
                itemElement.appendChild(details);

                cartItems.appendChild(itemElement);
            });
        }

        cartCount.textContent =
            `${totalQuantity} item${totalQuantity !== 1 ? "s" : ""}`;

        const total = data.total ?? calculatedTotal;

        cartTotal.textContent =
            `₹${Number(total).toFixed(2)}`;

    } catch (error) {

        console.error("Cart error:", error);
    }
}


// Handle session button
sessionButton.addEventListener("click", startSession);


// Handle chat form
chatForm.addEventListener("submit", async (event) => {

    event.preventDefault();

    const message = messageInput.value.trim();

    if (!message) {
        return;
    }

    messageInput.value = "";

    await sendMessage(message);
});


// Restore an existing browser session
if (accessToken) {

    updateConnectionStatus(true);

    loadCart();
}
