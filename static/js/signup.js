document.getElementById("signupBtn").onclick = function () {

    const form = document.getElementById("signupForm");
    const data = new FormData(form);

    fetch("/signup_blockchain", {
        method: "POST",
        body: data
    })
    .then(res => res.json())
    .then(data => {
        if (data.status === "success") {
            // Instant redirect to login page!
            window.location.href = "/login";
        } else {
            alert("❌ " + data.message);
        }
    })
    .catch(() => {
        alert("Server error");
    });
};