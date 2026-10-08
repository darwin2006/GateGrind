/**
 * Frontend logic for problems listing page (problems.html).
 */

document.addEventListener('DOMContentLoaded', () => {
    const problemsBody = document.getElementById('problems-body');
    const searchInput = document.getElementById('search-input');
    const topicFilter = document.getElementById('topic-filter');
    const diffFilter = document.getElementById('difficulty-filter');
    const statusFilter = document.getElementById('status-filter');
    const resetBtn = document.getElementById('reset-filters');
    const countSummary = document.querySelector('.font-body-sm.text-on-surface-variant');

    let loadedProblems = [];

    // Helper to sanitize HTML content to prevent XSS
    function escapeHtml(str) {
        if (!str) return '';
        return String(str)
            .replace(/&/g, '&amp;')
            .replace(/</g, '&lt;')
            .replace(/>/g, '&gt;')
            .replace(/"/g, '&quot;')
            .replace(/'/g, '&#039;');
    }

    // Helper to get difficulty badge styles
    function getDifficultyBadgeClass(difficulty) {
        const diff = (difficulty || '').toLowerCase();
        if (diff === 'easy') {
            return 'bg-surface-container-highest text-primary';
        } else if (diff === 'medium') {
            return 'bg-tertiary-fixed text-tertiary';
        } else if (diff === 'hard') {
            return 'bg-error-container text-error';
        }
        return 'bg-surface-container-highest text-primary';
    }

    // Render problem rows into table body
    function renderProblems(problems) {
        if (!problemsBody) return;

        if (problems.length === 0) {
            problemsBody.innerHTML = `
                <tr>
                    <td colspan="7" class="py-8 text-center text-on-surface-variant font-body-md">
                        No problems found matching your criteria.
                    </td>
                </tr>
            `;
            if (countSummary) {
                countSummary.innerHTML = `Showing <span class="font-medium text-on-surface">0</span> problems`;
            }
            return;
        }

        const rowsHtml = problems.map((prob, index) => {
            const probId = escapeHtml(prob.id);
            const title = escapeHtml(prob.title);
            const difficulty = escapeHtml(prob.difficulty || 'Easy');
            const diffClass = getDifficultyBadgeClass(difficulty);
            const isRowAlt = index % 2 === 1 ? 'bg-surface-container-low/40' : 'bg-surface-container-lowest';

            return `
                <tr class="problem-row ${isRowAlt} hover:bg-surface-container-low transition-colors group" 
                    data-id="${probId}" data-diff="${difficulty}" data-status="unsolved" data-topic="Combinational">
                    <td class="py-4 pl-6 pr-3 text-center">
                        <span class="inline-flex items-center justify-center w-5 h-5 rounded-full bg-surface-container text-outline" title="Unsolved">
                            <span class="w-2 h-2 rounded-full bg-outline-variant"></span>
                        </span>
                    </td>
                    <td class="py-4 px-4">
                        <div class="flex items-center gap-2.5">
                            <span class="font-code-sm text-code-sm text-on-surface-variant font-medium">#${index + 1}</span>
                            <a class="font-label-md text-label-md text-on-surface font-medium hover:text-primary transition-colors flex items-center gap-1.5" href="problem.html?id=${probId}">
                                ${title}
                                <span class="material-symbols-outlined text-outline text-[16px] opacity-0 group-hover:opacity-100 transition-opacity">arrow_forward</span>
                            </a>
                        </div>
                    </td>
                    <td class="py-4 px-4">
                        <span class="inline-flex items-center px-2.5 py-0.5 rounded-md bg-primary-fixed text-primary font-label-sm text-label-sm font-medium">
                            Combinational
                        </span>
                    </td>
                    <td class="py-4 px-4">
                        <span class="inline-flex items-center px-2 py-0.5 rounded-md ${diffClass} font-label-sm text-label-sm font-medium">
                            ${difficulty}
                        </span>
                    </td>
                    <td class="py-4 px-4">
                        <div class="flex items-center gap-2">
                            <span class="font-code-sm text-code-sm text-on-surface font-medium">88.4%</span>
                            <div class="w-16 h-1.5 bg-surface-container rounded-full overflow-hidden">
                                <div class="bg-primary h-full rounded-full" style="width: 88.4%"></div>
                            </div>
                        </div>
                    </td>
                    <td class="py-4 px-4">
                        <div class="flex items-center gap-1.5 font-code-sm text-code-sm text-on-surface-variant">
                            <span class="material-symbols-outlined text-[15px] text-outline">tune</span>
                            16 vectors
                        </div>
                    </td>
                    <td class="py-4 pr-6 pl-4 text-right">
                        <a class="inline-flex items-center justify-center px-3 py-1.5 rounded-lg bg-primary-container text-on-primary hover:bg-primary font-label-sm text-label-sm font-medium transition-colors shadow-sm" href="problem.html?id=${probId}">
                            Solve
                        </a>
                    </td>
                </tr>
            `;
        }).join('');

        problemsBody.innerHTML = rowsHtml;

        if (countSummary) {
            countSummary.innerHTML = `Showing <span class="font-medium text-on-surface">1-${problems.length}</span> of <span class="font-medium text-on-surface">${problems.length}</span> problems`;
        }
    }

    // Filter problems on client side
    function filterProblems() {
        const query = (searchInput?.value || '').toLowerCase().trim();
        const topicVal = topicFilter?.value || 'all';
        const diffVal = diffFilter?.value || 'all';
        const statusVal = statusFilter?.value || 'all';

        const filtered = loadedProblems.filter(prob => {
            const titleMatch = prob.title.toLowerCase().includes(query) || prob.id.toLowerCase().includes(query);
            const diffMatch = diffVal === 'all' || prob.difficulty.toLowerCase() === diffVal.toLowerCase();
            // Topic & status are client-side filters for UI compatibility
            const topicMatch = topicVal === 'all' || true;
            const statusMatch = statusVal === 'all' || true;

            return titleMatch && diffMatch && topicMatch && statusMatch;
        });

        renderProblems(filtered);
    }

    // Fetch and initialize problems list
    async function loadProblems() {
        try {
            if (problemsBody) {
                problemsBody.innerHTML = `
                    <tr>
                        <td colspan="7" class="py-8 text-center text-on-surface-variant font-body-md">
                            Loading problems...
                        </td>
                    </tr>
                `;
            }
            loadedProblems = await API.getProblems();
            renderProblems(loadedProblems);
        } catch (err) {
            console.error('Error loading problems:', err);
            if (problemsBody) {
                problemsBody.innerHTML = `
                    <tr>
                        <td colspan="7" class="py-8 text-center text-error font-body-md">
                            Unable to load problems from backend service. Please check your server connection.
                        </td>
                    </tr>
                `;
            }
        }
    }

    // Event listeners for filters
    if (searchInput) searchInput.addEventListener('input', filterProblems);
    if (topicFilter) topicFilter.addEventListener('change', filterProblems);
    if (diffFilter) diffFilter.addEventListener('change', filterProblems);
    if (statusFilter) statusFilter.addEventListener('change', filterProblems);

    if (resetBtn) {
        resetBtn.addEventListener('click', () => {
            if (searchInput) searchInput.value = '';
            if (topicFilter) topicFilter.value = 'all';
            if (diffFilter) diffFilter.value = 'all';
            if (statusFilter) statusFilter.value = 'all';
            renderProblems(loadedProblems);
        });
    }

    // Initial load
    loadProblems();
});
