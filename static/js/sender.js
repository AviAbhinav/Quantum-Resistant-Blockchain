document.getElementById("sendBtn").onclick = function () {

    const form = document.getElementById("txForm");
    const data = new FormData(form);

    const receiver = form.receiver.value;
    const amount = form.amount.value;
    const detail = form.detail ? form.detail.value : "";

    fetch("/create_transaction", {
        method: "POST",
        body: data
    })
    .then(res => res.json())
    .then(data => {

        if (data.status === "success") {

            document.getElementById("resultBox").classList.remove("hidden");

            document.getElementById("blockId").innerText = data.block_index;
            document.getElementById("sender").innerText = data.sender || "You";
            document.getElementById("receiver").innerText = data.receiver || receiver;
            document.getElementById("amount").innerText = data.amount != null ? data.amount : amount;
            const detailEl = document.getElementById("detailOut");
            if (detailEl) detailEl.innerText = detail || "—";
            document.getElementById("hashBox").innerText = data.hash;

            // Hide form after success
            document.getElementById("txForm").style.display = "none";

        } else {
            alert("❌ " + data.message);
        }

    })
    .catch(() => {
        alert("Server error");
    });
};


// 🔁 Send Again
function sendAgain() {
    location.reload();
}

// ⬅ Back
function goDashboard() {
    window.location.href = "/dashboard";
}