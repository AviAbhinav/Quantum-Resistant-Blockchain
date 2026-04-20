document.getElementById("loginBtn").onclick = function () {

    const form = document.getElementById("loginForm");
    const data = new FormData(form);

    fetch("/auth", {
        method: "POST",
        body: data
    })
    .then(res => res.json())
    .then(data => {

        if (data.status === "success") {
            // Set a temporary flag so the dashboard knows to show the welcome toast
            sessionStorage.setItem('justLoggedIn', 'true');
            window.location.href = "/dashboard";
        } else {
            alert("❌ " + data.message);
        }

    })
    .catch(() => {
        alert("Server error");
    });
};