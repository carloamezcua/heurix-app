/** @type {import('tailwindcss').Config} */
module.exports = {
    content: [
        "./app/static/index.html",
        "./app/static/js/**/*.js",
    ],
    theme: {
        extend: {
            fontFamily: {
                sans: ["Inter", "system-ui", "-apple-system", "BlinkMacSystemFont", "Segoe UI", "sans-serif"],
                mono: ["JetBrains Mono", "ui-monospace", "SFMono-Regular", "Menlo", "monospace"],
            },
        },
    },
    plugins: [],
};
