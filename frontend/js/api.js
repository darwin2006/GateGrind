/**
 * API client for the VLSI Practice Platform backend.
 * Provides helper functions for fetching problems and submitting code.
 */

const API = {
    baseUrl: '',

    /**
     * Retrieves all public problems.
     * @returns {Promise<Array<{id: string, title: string, difficulty: string}>>}
     */
    async getProblems() {
        try {
            const response = await fetch(`${this.baseUrl}/api/problems`);
            if (!response.ok) {
                throw new Error(`Server returned status ${response.status}`);
            }
            return await response.json();
        } catch (err) {
            console.error('Failed to fetch problems:', err);
            throw err;
        }
    },

    /**
     * Retrieves detailed problem information by problem ID.
     * @param {string} problemId 
     * @returns {Promise<{id: string, title: string, description: string, difficulty: string, starter_code: string}>}
     */
    async getProblem(problemId) {
        try {
            const response = await fetch(`${this.baseUrl}/api/problems/${encodeURIComponent(problemId)}`);
            if (response.status === 404) {
                throw new Error(`Problem '${problemId}' not found.`);
            }
            if (!response.ok) {
                throw new Error(`Server returned status ${response.status}`);
            }
            return await response.json();
        } catch (err) {
            console.error(`Failed to fetch problem '${problemId}':`, err);
            throw err;
        }
    },

    /**
     * Submits code solution for grading.
     * @param {string} problemId 
     * @param {string} code 
     * @returns {Promise<{id: string, problem_id: string, status: string, message?: string, details?: string, submitted_at: string}>}
     */
    async submitSolution(problemId, code) {
        if (!code || !code.trim()) {
            throw new Error('Submission code cannot be empty.');
        }

        try {
            const response = await fetch(`${this.baseUrl}/api/problems/${encodeURIComponent(problemId)}/submit`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({ code })
            });

            const data = await response.json();
            if (!response.ok) {
                const errorMsg = data.detail || `Submission failed with status ${response.status}`;
                throw new Error(errorMsg);
            }
            return data;
        } catch (err) {
            console.error(`Submission error for problem '${problemId}':`, err);
            throw err;
        }
    }
};
