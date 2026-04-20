function verifyChain() {
    fetch('/verify_chain')
    .then(res => res.json())
    .then(data => {
        if (data.valid) {
            document.getElementById("status").innerText = "✅ Blockchain Secure";
            alert("Blockchain is VALID");
        } else {
            document.getElementById("status").innerText = "❌ Tampered!";
            alert("Blockchain compromised!");
        }
    });
}

function goToTx() {
    window.location.href = "/create_transaction";
}