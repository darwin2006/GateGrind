/**
 * Frontend logic for individual problem page (problem.html).
 * Manages problem loading, Monaco editor setup, and code submission.
 */

document.addEventListener('DOMContentLoaded', () => {
    let monacoEditor = null;
    let currentProblem = null;
    let isSubmitting = false;

    // Retrieve problem ID from URL query parameter, default to 'mux2to1'
    const urlParams = new URLSearchParams(window.location.search);
    const problemId = urlParams.get('id') || 'mux2to1';

    // UI Element references
    const titleEl = document.getElementById('problem-title');
    const diffEl = document.getElementById('problem-difficulty');
    const statementEl = document.getElementById('problem-statement');
    const runBtn = document.getElementById('run-btn');
    const submitBtn = document.getElementById('submit-btn');
    const resetBtn = document.getElementById('reset-code-btn');
    const getHintBtn = document.getElementById('get-hint-btn');
    const outputContainer = document.getElementById('output-container');
    const editorContainer = document.getElementById('monaco-editor-container');

    // Helper to sanitize text output to prevent XSS
    function escapeHtml(str) {
        if (!str) return '';
        return String(str)
            .replace(/&/g, '&amp;')
            .replace(/</g, '&lt;')
            .replace(/>/g, '&gt;')
            .replace(/"/g, '&quot;')
            .replace(/'/g, '&#039;');
    }

    // Helper to format difficulty badge styling
    function getDifficultyBadgeClass(difficulty) {
        const diff = (difficulty || '').toLowerCase();
        if (diff === 'easy') {
            return 'bg-[#DCFCE7] text-[#16A34A]';
        } else if (diff === 'medium') {
            return 'bg-[#FEF3C7] text-[#D97706]';
        } else if (diff === 'hard') {
            return 'bg-[#FEE2E2] text-[#DC2626]';
        }
        return 'bg-[#DCFCE7] text-[#16A34A]';
    }

    // Convert markdown description into clean HTML
    function formatDescription(markdown) {
        if (!markdown) return '';
        const lines = markdown.split('\n');
        let html = '';
        let inTable = false;
        let tableHeaderDone = false;

        for (let line of lines) {
            const trimmed = line.trim();
            
            // Skip markdown table delimiter lines like |---|---|
            if (/^\|[:\s\-]+(\||$)/.test(trimmed)) {
                continue;
            }

            if (trimmed.startsWith('|')) {
                const cells = trimmed.split('|').filter((_, i, a) => i > 0 && i < a.length - 1).map(c => c.trim());
                if (!inTable) {
                    inTable = true;
                    tableHeaderDone = false;
                    html += '<div class="overflow-hidden rounded-xl bg-surface-container-low shadow-sm my-4"><table class="w-full text-left font-body-sm text-body-sm">';
                    html += '<thead class="bg-surface-container text-secondary font-medium"><tr>';
                    cells.forEach(c => { html += `<th class="py-2.5 px-4 font-label-sm text-label-sm">${escapeHtml(c)}</th>`; });
                    html += '</tr></thead><tbody class="divide-y-0 text-on-surface font-body-sm text-body-sm">';
                } else if (!tableHeaderDone) {
                    tableHeaderDone = true;
                    html += '<tr>';
                    cells.forEach(c => { html += `<td class="py-2.5 px-4 font-code-md text-code-md font-semibold text-[#4F46E5]">${escapeHtml(c)}</td>`; });
                    html += '</tr>';
                } else {
                    html += '<tr class="hover:bg-surface-container-lowest/50 transition-colors">';
                    cells.forEach(c => { html += `<td class="py-2.5 px-4">${escapeHtml(c)}</td>`; });
                    html += '</tr>';
                }
                continue;
            } else if (inTable) {
                inTable = false;
                html += '</tbody></table></div>';
            }

            if (trimmed.startsWith('# ')) {
                html += `<h1 class="font-headline-lg text-headline-lg text-on-surface font-semibold tracking-tight mt-4 mb-2">${escapeHtml(trimmed.substring(2))}</h1>`;
            } else if (trimmed.startsWith('## ')) {
                html += `<h2 class="font-headline-sm text-headline-sm text-on-surface font-semibold mt-6 mb-3">${escapeHtml(trimmed.substring(3))}</h2>`;
            } else if (trimmed.startsWith('### ')) {
                html += `<h3 class="font-label-md text-label-md font-semibold text-on-surface uppercase tracking-wider text-xs mt-4 mb-2">${escapeHtml(trimmed.substring(4))}</h3>`;
            } else if (trimmed.startsWith('- ')) {
                const content = escapeHtml(trimmed.substring(2)).replace(/`([^`]+)`/g, '<code class="font-code-md text-code-md text-[#4F46E5] font-medium bg-surface-container px-1.5 py-0.5 rounded">$1</code>');
                html += `<li class="font-body-md text-body-md text-on-surface leading-relaxed ml-4 list-disc">${content}</li>`;
            } else if (trimmed.length > 0) {
                const content = escapeHtml(trimmed).replace(/`([^`]+)`/g, '<code class="font-code-md text-code-md text-[#4F46E5] font-medium bg-surface-container px-1.5 py-0.5 rounded">$1</code>');
                html += `<p class="font-body-md text-body-md text-on-surface leading-relaxed mb-3">${content}</p>`;
            }
        }

        if (inTable) {
            html += '</tbody></table></div>';
        }

        return html;
    }

    // Initialize Monaco Editor
    function initMonaco(starterCode) {
        if (!editorContainer) return;

        if (typeof require !== 'undefined') {
            require.config({ paths: { 'vs': 'https://cdnjs.cloudflare.com/ajax/libs/monaco-editor/0.45.0/min/vs' } });
            require(['vs/editor/editor.main'], function() {
                // Register Verilog tokens if not present
                try {
                    monaco.languages.register({ id: 'verilog' });
                    monaco.languages.setMonarchTokensProvider('verilog', {
                        tokenizer: {
                            root: [
                                [/\b(module|endmodule|input|output|inout|wire|reg|always|assign|begin|end|if|else|case|endcase|default|parameter|localparam)\b/, 'keyword'],
                                [/\b(posedge|negedge)\b/, 'keyword.directive'],
                                [/[0-9]+'[bBoOdDhH][0-9a-fA-F_]+/, 'number'],
                                [/\b[0-9]+\b/, 'number'],
                                [/\/\/.*/, 'comment'],
                                [/\/\*[\s\S]*?\*\//, 'comment']
                            ]
                        }
                    });
                } catch (e) {
                    // Monaco language might already be registered
                }

                monacoEditor = monaco.editor.create(editorContainer, {
                    value: starterCode || '',
                    language: 'verilog',
                    theme: 'vs', // Light theme strictly required
                    automaticLayout: true,
                    minimap: { enabled: false },
                    fontSize: 13,
                    lineNumbers: 'on',
                    scrollBeyondLastLine: false,
                    padding: { top: 12, bottom: 12 },
                    fontFamily: "'JetBrains Mono', monospace"
                });
            });
        }
    }

    // Render submission result in Output Panel
    function renderResult(result) {
        if (!outputContainer) return;

        const status = result.status;
        const message = escapeHtml(result.message || '');
        const details = escapeHtml(result.details || '');
        const runtimeMs = typeof result.runtime_ms === 'number' ? result.runtime_ms : 0;

        let badgeTitle = '';
        let badgeStyle = '';
        let iconName = '';

        if (status === 'PASS') {
            badgeTitle = 'Accepted';
            badgeStyle = 'bg-[#DCFCE7] border border-green-200';
            iconName = 'check_circle';
        } else if (status === 'FAIL') {
            badgeTitle = 'Wrong Answer';
            badgeStyle = 'bg-[#FEE2E2] border border-red-200';
            iconName = 'error';
        } else if (status === 'COMPILE_ERROR') {
            badgeTitle = 'Compilation Error';
            badgeStyle = 'bg-[#FEE2E2] border border-red-200';
            iconName = 'terminal';
        } else if (status === 'TIMEOUT') {
            badgeTitle = 'Time Limit Exceeded';
            badgeStyle = 'bg-[#FEF3C7] border border-amber-200';
            iconName = 'timer_off';
        } else {
            badgeTitle = 'Error';
            badgeStyle = 'bg-[#FEE2E2] border border-red-200';
            iconName = 'warning';
        }

        const iconColor = status === 'PASS' ? 'text-[#16A34A]' : (status === 'TIMEOUT' ? 'text-[#D97706]' : 'text-[#DC2626]');
        const textColor = status === 'PASS' ? 'text-[#16A34A]' : (status === 'TIMEOUT' ? 'text-[#D97706]' : 'text-[#DC2626]');

        outputContainer.innerHTML = `
            <div class="rounded-xl p-4 ${badgeStyle} flex items-start justify-between shadow-xs">
                <div class="flex items-start gap-3 w-full">
                    <span class="material-symbols-outlined ${iconColor} text-[22px] shrink-0 mt-0.5">${iconName}</span>
                    <div class="flex-1">
                        <div class="flex items-center justify-between">
                            <h4 class="font-headline-sm text-headline-sm ${textColor} font-semibold leading-tight">${badgeTitle}</h4>
                            <span class="font-code-sm text-code-sm text-secondary bg-surface-container-lowest px-2.5 py-0.5 rounded shadow-xs font-mono">${runtimeMs} ms</span>
                        </div>
                        ${message ? `<p class="font-body-md text-body-md text-on-surface font-medium mt-1">${message}</p>` : ''}
                        ${details ? `
                            <div class="mt-3 font-code-sm text-code-sm bg-surface-container-lowest text-on-surface px-3 py-2.5 rounded-lg font-mono shadow-xs overflow-x-auto max-h-60 border border-surface-container">
                                <pre class="whitespace-pre-wrap">${details}</pre>
                            </div>
                        ` : ''}
                    </div>
                </div>
            </div>
            <div class="grid grid-cols-2 gap-3 mt-3">
                <div class="bg-surface-container-low p-3 rounded-xl shadow-xs">
                    <span class="font-label-sm text-label-sm text-secondary block">Simulation Runtime</span>
                    <span class="font-code-md text-code-md font-semibold text-on-surface">${runtimeMs} ms</span>
                </div>
                <div class="bg-surface-container-low p-3 rounded-xl shadow-xs">
                    <span class="font-label-sm text-label-sm text-secondary block">Verification Engine</span>
                    <span class="font-code-md text-code-md font-semibold text-on-surface">Icarus Verilog</span>
                </div>
            </div>
        `;
    }

    // Render loading state in Output Panel
    function renderLoadingState() {
        if (!outputContainer) return;
        outputContainer.innerHTML = `
            <div class="rounded-xl p-6 bg-surface-container-low flex items-center justify-center gap-3">
                <span class="material-symbols-outlined text-[#4F46E5] text-[24px] animate-spin">sync</span>
                <span class="font-label-md text-label-md text-on-surface font-medium">Grading submission against testbench...</span>
            </div>
        `;
    }

    // Submit code to backend
    async function submitCode() {
        if (isSubmitting) return;

        let code = '';
        if (monacoEditor) {
            code = monacoEditor.getValue();
        }

        if (!code || !code.trim()) {
            if (outputContainer) {
                outputContainer.innerHTML = `
                    <div class="rounded-xl p-4 bg-[#FEE2E2] border border-red-200 flex items-center gap-3">
                        <span class="material-symbols-outlined text-[#DC2626] text-[20px]">error</span>
                        <span class="font-body-md text-body-md text-[#DC2626] font-medium">Submission code cannot be empty. Please enter your Verilog implementation.</span>
                    </div>
                `;
            }
            return;
        }

        isSubmitting = true;
        if (runBtn) { runBtn.disabled = true; runBtn.classList.add('opacity-50', 'cursor-not-allowed'); }
        if (submitBtn) { submitBtn.disabled = true; submitBtn.classList.add('opacity-50', 'cursor-not-allowed'); }

        renderLoadingState();

        try {
            const result = await API.submitSolution(problemId, code);
            renderResult(result);
        } catch (err) {
            console.error('Submission error:', err);
            if (outputContainer) {
                outputContainer.innerHTML = `
                    <div class="rounded-xl p-4 bg-[#FEE2E2] border border-red-200 flex items-center gap-3">
                        <span class="material-symbols-outlined text-[#DC2626] text-[20px]">error</span>
                        <span class="font-body-md text-body-md text-[#DC2626] font-medium">${escapeHtml(err.message || 'Submission failed. Please check server logs.')}</span>
                    </div>
                `;
            }
        } finally {
            isSubmitting = false;
            if (runBtn) { runBtn.disabled = false; runBtn.classList.remove('opacity-50', 'cursor-not-allowed'); }
            if (submitBtn) { submitBtn.disabled = false; submitBtn.classList.remove('opacity-50', 'cursor-not-allowed'); }
        }
    }

    // Fetch problem details and set up UI
    async function loadProblem() {
        try {
            currentProblem = await API.getProblem(problemId);

            // Populate title
            if (titleEl) {
                titleEl.textContent = `${currentProblem.id === 'mux2to1' ? '1. ' : ''}${currentProblem.title}`;
            }

            // Populate difficulty
            if (diffEl) {
                diffEl.textContent = currentProblem.difficulty;
                diffEl.className = `font-label-sm text-label-sm px-2.5 py-0.5 rounded-full font-medium ${getDifficultyBadgeClass(currentProblem.difficulty)}`;
            }

            // Populate description if statement element is available
            if (statementEl && currentProblem.description) {
                statementEl.innerHTML = formatDescription(currentProblem.description);
            }

            // Initialize Monaco Editor with starter code
            initMonaco(currentProblem.starter_code);

        } catch (err) {
            console.error('Failed to load problem details:', err);
            if (titleEl) titleEl.textContent = 'Problem Not Found';
            if (statementEl) {
                statementEl.innerHTML = `
                    <div class="rounded-xl p-4 bg-[#FEE2E2] border border-red-200 text-[#DC2626] font-body-md">
                        The requested problem '${escapeHtml(problemId)}' could not be loaded. Please return to the problems list.
                    </div>
                `;
            }
            if (runBtn) runBtn.disabled = true;
            if (submitBtn) submitBtn.disabled = true;
        }
    }

    // Event listeners
    if (runBtn) runBtn.addEventListener('click', submitCode);
    if (submitBtn) submitBtn.addEventListener('click', submitCode);

    if (resetBtn) {
        resetBtn.addEventListener('click', () => {
            if (monacoEditor && currentProblem && currentProblem.starter_code) {
                monacoEditor.setValue(currentProblem.starter_code);
            }
        });
    }

    // Ensure Get Hint button remains disabled with 'Coming soon' tooltip as per prompt requirement
    if (getHintBtn) {
        getHintBtn.disabled = true;
        getHintBtn.title = 'Coming soon';
        getHintBtn.classList.add('opacity-50', 'cursor-not-allowed');
    }

    // Initial problem load
    loadProblem();
});
