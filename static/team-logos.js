document.addEventListener("DOMContentLoaded", function () {

    const teams = [
        "CSK", "MI", "RCB", "KKR", "SRH",
        "RR", "DC", "PBKS", "GT", "LSG"
    ];

    const script = document.querySelector(
        'script[src*="team-logos.js"]'
    );

    const logoPath = new URL(
        "images/teams/",
        script.src
    ).href;

    // Remove old circular team badges
    document.querySelectorAll(".team-crest").forEach(function (circle) {

        const team = circle.textContent.trim();
        const parent = circle.parentElement;

        // Keep team name if circle was the only label
        if (teams.includes(team) &&
            !parent.textContent.replace(team, "").trim()) {

            circle.replaceWith(
                document.createTextNode(team)
            );

        } else {
            circle.remove();
        }

    });

    // Add logo beside team name
    const walker = document.createTreeWalker(
        document.body,
        NodeFilter.SHOW_TEXT
    );

    const nodes = [];

    while (walker.nextNode()) {
        nodes.push(walker.currentNode);
    }

    const regex = /\b(CSK|MI|RCB|KKR|SRH|RR|DC|PBKS|GT|LSG)\b/g;

    nodes.forEach(function (node) {

        const parent = node.parentElement;

        if (!parent) return;

        if (parent.closest(
            "script, style, option, textarea"
        )) return;

        const text = node.textContent;

        regex.lastIndex = 0;

        if (!regex.test(text)) return;

        regex.lastIndex = 0;

        const fragment = document.createDocumentFragment();

        let lastIndex = 0;
        let match;

        while ((match = regex.exec(text)) !== null) {

            const team = match[0];

            fragment.appendChild(
                document.createTextNode(
                    text.slice(lastIndex, match.index)
                )
            );

            // Avoid adding another logo if one exists
            if (!parent.querySelector("img")) {

                const img = document.createElement("img");

                img.src = logoPath + team + ".webp";
                img.alt = team;
                img.className = "ipl-team-logo";

                img.style.cssText =
                    "width:40px;" +
                    "height:40px;" +
                    "object-fit:contain;" +
                    "vertical-align:middle;" +
                    "margin:0 8px;";

                img.onerror = function () {
                    this.remove();
                };

                fragment.appendChild(img);
            }

            fragment.appendChild(
                document.createTextNode(team)
            );

            lastIndex = match.index + team.length;
        }

        fragment.appendChild(
            document.createTextNode(
                text.slice(lastIndex)
            )
        );

        parent.replaceChild(fragment, node);

    });

});
