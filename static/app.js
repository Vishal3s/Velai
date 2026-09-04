document.addEventListener('DOMContentLoaded', () => {
    // State
    let currentJobs = [];
    let recentJobs = [];
    let ragJobs = [];
    let locationGroups = {};
    let selectedJob = null;
    let activeTab = 'All Jobs';
    let activeMode = 'recent'; // 'recent' or 'rag'
    let currentSearchRole = '';
    let currentSearchLoc = '';

    // Infinite Scroll State
    let currentPage = 1;
    let hasMorePages = true;
    let isLoadingMore = false;
    const PAGE_LIMIT = 8;

    // DOM Elements
    const searchForm = document.getElementById('search-form');
    const roleInput = document.getElementById('role-input');
    const locationInput = document.getElementById('location-input');
    const suggestionsDropdown = document.getElementById('suggestions-dropdown');
    const locationSuggestionsDropdown = document.getElementById('location-suggestions-dropdown');
    const loader = document.getElementById('loader');
    const loaderMsg = document.getElementById('loader-msg');
    const dashboard = document.getElementById('dashboard');
    const totalJobsCount = document.getElementById('total-jobs-count');
    const activeJobsCount = document.getElementById('active-jobs-count');
    const deactiveJobsCount = document.getElementById('deactive-jobs-count');
    const sourcesTags = document.getElementById('sources-tags');
    const locationTabs = document.getElementById('location-tabs');
    const jobsGrid = document.getElementById('jobs-grid');
    const infiniteScrollLoader = document.getElementById('infinite-scroll-loader');

    // Header Nav Pills & Pipeline Section
    const navDashboard = document.getElementById('nav-dashboard');
    const navPipeline = document.getElementById('nav-pipeline');
    const navScreening = document.getElementById('nav-screening');
    const navAnalytics = document.getElementById('nav-analytics');
    const navSettings = document.getElementById('nav-settings');
    const pipelineSection = document.getElementById('pipeline-section');
    const quickFilterInput = document.getElementById('quick-filter-input');
    const filterSourceBtn = document.getElementById('filter-source-btn');
    const sourceFilterPanel = document.getElementById('source-filter-panel');
    const sourceFilterChips = document.getElementById('source-filter-chips');
    let selectedSources = new Set();

    // Feed Mode Elements
    const modeRecentBtn = document.getElementById('mode-recent-btn');
    const modeRagBtn = document.getElementById('mode-rag-btn');
    const modeSavedBtn = document.getElementById('mode-saved-btn');
    const modeTrackerBtn = document.getElementById('mode-tracker-btn');
    const savedJobsCount = document.getElementById('saved-jobs-count');
    const trackedAppsCount = document.getElementById('tracked-apps-count');
    const drawerSaveBtn = document.getElementById('drawer-save-btn');
    const autoRefreshBadge = document.getElementById('auto-refresh-badge');

    let savedJobsList = [];
    let trackedAppsList = [];

    // Navigation Pill Listeners
    if (navDashboard) {
        navDashboard.addEventListener('click', () => {
            document.querySelectorAll('.nav-pill').forEach(p => p.classList.remove('active'));
            navDashboard.classList.add('active');
            if (pipelineSection) pipelineSection.classList.add('hidden');
            window.scrollTo({ top: 0, behavior: 'smooth' });
        });
    }
    if (navPipeline) {
        navPipeline.addEventListener('click', () => {
            document.querySelectorAll('.nav-pill').forEach(p => p.classList.remove('active'));
            navPipeline.classList.add('active');
            if (pipelineSection) {
                pipelineSection.classList.remove('hidden');
                pipelineSection.scrollIntoView({ behavior: 'smooth' });
            }
        });
    }
    if (navScreening) {
        navScreening.addEventListener('click', () => {
            openResumeModal();
        });
    }
    if (navAnalytics) {
        navAnalytics.addEventListener('click', () => {
            document.querySelectorAll('.nav-pill').forEach(p => p.classList.remove('active'));
            navAnalytics.classList.add('active');
            const sec = document.querySelector('.status-analytics-section');
            if (sec) sec.scrollIntoView({ behavior: 'smooth' });
        });
    }
    if (navSettings) {
        navSettings.addEventListener('click', () => {
            loadSettings();
            if (settingsModal) settingsModal.classList.remove('hidden');
        });
    }

    if (quickFilterInput) {
        quickFilterInput.addEventListener('input', (e) => {
            const query = e.target.value.toLowerCase().trim();
            if (!query) {
                renderJobs(locationGroups[activeTab] || currentJobs);
                return;
            }
            const filtered = currentJobs.filter(j => 
                (j.title && j.title.toLowerCase().includes(query)) ||
                (j.company && j.company.toLowerCase().includes(query)) ||
                (j.location && j.location.toLowerCase().includes(query)) ||
                (j.skills && j.skills.some(s => s.toLowerCase().includes(query)))
            );
            renderJobs(filtered);
        });
    }

    function getAuthHeaders() {
        const token = localStorage.getItem('access_token');
        const headers = { 'Content-Type': 'application/json' };
        if (token) {
            headers['Authorization'] = `Bearer ${token}`;
        }
        return headers;
    }

    async function fetchSavedJobs() {
        try {
            const res = await fetch('/api/jobs/saved', { headers: getAuthHeaders(), credentials: 'include' });
            if (res.ok) {
                const data = await res.json();
                savedJobsList = data.saved_jobs || [];
                savedJobsCount.textContent = savedJobsList.length;
            }
        } catch (e) { console.log('Error fetching saved jobs:', e); }
    }

    async function fetchTrackedApps() {
        try {
            const res = await fetch('/api/applications/history', { headers: getAuthHeaders(), credentials: 'include' });
            if (res.ok) {
                const data = await res.json();
                trackedAppsList = data.applications || [];
                trackedAppsCount.textContent = trackedAppsList.length;
            }
        } catch (e) { console.log('Error fetching tracked apps:', e); }
    }

    fetchSavedJobs();
    fetchTrackedApps();

    if (drawerSaveBtn) {
        drawerSaveBtn.addEventListener('click', async (e) => {
            e.preventDefault();
            e.stopPropagation();
            if (!selectedJob) return;

            const existingIndex = savedJobsList.findIndex(s => String(s.job_id) === String(selectedJob.id));
            
            if (existingIndex !== -1) {
                // Already saved -> delete/unsave
                const savedObj = savedJobsList[existingIndex];
                try {
                    const res = await fetch(`/api/jobs/saved/${savedObj.id}`, { method: 'DELETE', headers: getAuthHeaders(), credentials: 'include' });
                    if (res.ok) {
                        drawerSaveBtn.innerHTML = '<i class="fa-regular fa-bookmark"></i> Save Job';
                        drawerSaveBtn.classList.remove('saved-active');
                        await fetchSavedJobs();
                        if (activeMode === 'saved') {
                            modeSavedBtn.click();
                        }
                    }
                } catch (err) {
                    console.error('Failed to unsave job:', err);
                }
            } else {
                // Not saved -> save job
                try {
                    const res = await fetch('/api/jobs/save', {
                        method: 'POST',
                        headers: getAuthHeaders(),
                        credentials: 'include',
                        body: JSON.stringify({
                            job_id: String(selectedJob.id),
                            title: selectedJob.title || 'Untitled Role',
                            company: selectedJob.company || 'Unknown Company',
                            location: selectedJob.location || 'Remote',
                            salary: selectedJob.salary || 'Not Disclosed',
                            job_url: selectedJob.job_url || '#',
                            source: selectedJob.source || 'General'
                        })
                    });
                    if (res.ok) {
                        drawerSaveBtn.innerHTML = '<i class="fa-solid fa-bookmark highlight"></i> Saved';
                        drawerSaveBtn.classList.add('saved-active');
                        await fetchSavedJobs();
                    }
                } catch (err) {
                    console.error('Failed to save job:', err);
                }
            }
        });
    }

    if (modeSavedBtn) {
        modeSavedBtn.addEventListener('click', async () => {
            await fetchSavedJobs();
            activeMode = 'saved';
            if (modeSavedBtn) modeSavedBtn.classList.add('active');
            if (modeRecentBtn) modeRecentBtn.classList.remove('active');
            if (modeRagBtn) modeRagBtn.classList.remove('active');
            if (modeTrackerBtn) modeTrackerBtn.classList.remove('active');
            if (autoRefreshBadge) autoRefreshBadge.classList.add('hidden');
            if (infiniteScrollLoader) infiniteScrollLoader.classList.add('hidden');

            const formatted = savedJobsList.map(s => ({
                id: s.job_id,
                title: s.title,
                company: s.company,
                location: s.location || 'Remote',
                salary: s.salary || 'Not Disclosed',
                experience_required: 'Full time',
                job_url: s.job_url,
                source: s.source || 'Saved',
                description: `Saved Job. Title: ${s.title} at ${s.company}. Job Link: ${s.job_url}`
            }));

            currentJobs = formatted;
            locationGroups = { "Bookmarks / Saved Jobs": formatted };
            renderDashboard({ total_jobs: formatted.length, sources_searched: ["Saved Jobs"] });
        });
    }

    if (modeTrackerBtn) {
        modeTrackerBtn.addEventListener('click', async () => {
            await fetchTrackedApps();
            activeMode = 'tracker';
            if (modeTrackerBtn) modeTrackerBtn.classList.add('active');
            if (modeRecentBtn) modeRecentBtn.classList.remove('active');
            if (modeRagBtn) modeRagBtn.classList.remove('active');
            if (modeSavedBtn) modeSavedBtn.classList.remove('active');
            if (autoRefreshBadge) autoRefreshBadge.classList.add('hidden');
            if (infiniteScrollLoader) infiniteScrollLoader.classList.add('hidden');

            const formatted = trackedAppsList.map(a => ({
                id: a.job_id,
                title: a.title,
                company: a.company,
                location: a.location || 'N/A',
                salary: `Status: ${a.status}`,
                job_url: a.job_url,
                source: a.source || 'Tracker',
                description: `Tracked Application (${a.status}). Title: ${a.title} at ${a.company}. Applied At: ${a.applied_at || 'Recently'}. Notes: ${a.notes || 'None'}`
            }));

            currentJobs = formatted;
            locationGroups = { "Application Pipeline": formatted };
            renderDashboard({ total_jobs: formatted.length, sources_searched: ["Applications"] });
        });
    }

    // Profile Elements
    const candidateProfileSection = document.getElementById('candidate-profile-section');
    const profileFilename = document.getElementById('profile-filename');
    const profileRoleBadge = document.getElementById('profile-role-badge');
    const profileSkills = document.getElementById('profile-skills');
    const profileExp = document.getElementById('profile-exp');
    const profileEdu = document.getElementById('profile-edu');
    const clearProfileBtn = document.getElementById('clear-profile-btn');

    // RAG Resume Modal Elements
    const openResumeModalBtn = document.getElementById('open-resume-modal-btn');
    const heroUploadResumeBtn = document.getElementById('hero-upload-resume-btn');
    const resumeModal = document.getElementById('resume-modal');
    const closeResumeModalBtn = document.getElementById('close-resume-modal-btn');
    const cancelResumeBtn = document.getElementById('cancel-resume-btn');
    const resumeUploadForm = document.getElementById('resume-upload-form');
    const resumeDropzone = document.getElementById('resume-dropzone');
    const resumeFileInput = document.getElementById('resume-file-input');
    const selectedFileName = document.getElementById('selected-file-name');
    const resumeStatusMsg = document.getElementById('resume-status-msg');

    // Drawer Elements
    const jobDrawer = document.getElementById('job-drawer');
    const drawerSource = document.getElementById('drawer-source');
    const drawerTitle = document.getElementById('drawer-title');
    const drawerCompany = document.getElementById('drawer-company');
    const drawerLocation = document.getElementById('drawer-location');
    const drawerSalary = document.getElementById('drawer-salary');
    const drawerExp = document.getElementById('drawer-exp');
    const drawerSkills = document.getElementById('drawer-skills');
    const drawerDescription = document.getElementById('drawer-description');
    const drawerUrl = document.getElementById('drawer-url');
    const drawerApplyBtn = document.getElementById('drawer-apply-btn');

    // Drawer RAG Box
    const drawerRagBox = document.getElementById('drawer-rag-box');
    const drawerMatchBadge = document.getElementById('drawer-match-badge');
    const drawerMatchingSkills = document.getElementById('drawer-matching-skills');
    const drawerMissingSkills = document.getElementById('drawer-missing-skills');
    const drawerRagReason = document.getElementById('drawer-rag-reason');

    // Settings & Notify Modals
    const openSettingsModalBtn = document.getElementById('open-settings-modal-btn');
    const settingsModal = document.getElementById('settings-modal');
    const closeSettingsModalBtn = document.getElementById('close-settings-modal-btn');
    const cancelSettingsBtn = document.getElementById('cancel-settings-btn');
    const settingsForm = document.getElementById('settings-form');
    const smtpServerInput = document.getElementById('smtp-server-input');
    const smtpPortInput = document.getElementById('smtp-port-input');
    const smtpUserInput = document.getElementById('smtp-user-input');
    const smtpPassInput = document.getElementById('smtp-pass-input');
    const settingsAlertMsg = document.getElementById('settings-alert-msg');
    const testEmailBtn = document.getElementById('test-email-btn');

    const openNotifyModalBtn = document.getElementById('open-notify-modal-btn');
    const alertThisSearchBtn = document.getElementById('alert-this-search-btn');
    const notifyModal = document.getElementById('notify-modal');
    const closeNotifyModalBtn = document.getElementById('close-notify-modal-btn');
    const cancelNotifyBtn = document.getElementById('cancel-notify-btn');
    const notifyForm = document.getElementById('notify-form');
    const notifyEmail = document.getElementById('notify-email');
    const notifyRole = document.getElementById('notify-role');
    const notifyLocation = document.getElementById('notify-location');
    const notifyAlertMsg = document.getElementById('notify-alert-msg');

    const applyModal = document.getElementById('apply-modal');
    const closeModalBtn = document.getElementById('close-modal-btn');
    const cancelModalBtn = document.getElementById('cancel-modal-btn');
    const applyForm = document.getElementById('apply-form');
    const applicantName = document.getElementById('applicant-name');
    const applicantEmail = document.getElementById('applicant-email');
    const applicantPhone = document.getElementById('applicant-phone');
    const autoSubmitCheck = document.getElementById('auto-submit-check');
    const agentStatusBox = document.getElementById('agent-status-box');
    const agentStatusBadge = document.getElementById('agent-status-badge');
    const agentLogs = document.getElementById('agent-logs');

    function getSourceBadgeClass(source) {
        const src = (source || '').toLowerCase();
        if (src === 'naukri') return 'badge-naukri';
        if (src === 'linkedin') return 'badge-linkedin';
        if (src === 'indeed') return 'badge-indeed';
        return 'badge-remoteok';
    }

    // 1. Initial Load & Infinite Scroll Pagination
    let _retryTimer = null; // track retry timer so we don't double-retry

    async function loadRecentJobs(page = 1, append = false) {
        if (isLoadingMore) return;
        isLoadingMore = true;

        if (append) {
            infiniteScrollLoader.classList.remove('hidden');
        } else {
            loaderMsg.textContent = 'Loading latest job listings...';
            loader.classList.remove('hidden');
            if (dashboard) dashboard.classList.add('hidden');
        }

        let isRetrying = false;
        try {
            const res = await fetch(`/api/jobs/recent?page=${page}&limit=${PAGE_LIMIT}`);
            if (res.ok) {
                const data = await res.json();

                // Race-condition guard: server still warming up → retry every 3s
                if (!append && page === 1 && (!data.jobs || data.jobs.length === 0)) {
                    isRetrying = true;
                    loaderMsg.textContent = 'Fetching live jobs from sources... ⏳';
                    if (_retryTimer) clearTimeout(_retryTimer);
                    _retryTimer = setTimeout(() => {
                        isLoadingMore = false;
                        loadRecentJobs(1, false);
                    }, 3000);
                    return;
                }

                hasMorePages = data.has_more;
                currentPage = data.page;

                if (append) {
                    recentJobs = [...recentJobs, ...data.jobs];
                    currentJobs = recentJobs;
                    
                    // Merge location groups
                    if (data.location_groups) {
                        for (const cat in data.location_groups) {
                            if (locationGroups[cat]) {
                                locationGroups[cat] = [...locationGroups[cat], ...data.location_groups[cat]];
                            } else {
                                locationGroups[cat] = data.location_groups[cat];
                            }
                        }
                    }
                    
                    appendJobCards(data.jobs);
                } else {
                    recentJobs = data.jobs;
                    currentJobs = recentJobs;
                    locationGroups = data.location_groups;
                    renderDashboard(data);
                }
            } else {
                console.warn('Server error fetching jobs:', res.status);
            }
        } catch (e) {
            console.log('Error loading recent jobs:', e);
        } finally {
            if (!isRetrying) {
                isLoadingMore = false;
                loader.classList.add('hidden');
                if (dashboard) dashboard.classList.remove('hidden');
                if (!hasMorePages) {
                    infiniteScrollLoader.classList.add('hidden');
                } else {
                    infiniteScrollLoader.classList.remove('hidden');
                }
            }
        }
    }


    // Load Page 1 on Init
    loadRecentJobs(1, false);

    // Setup IntersectionObserver for Infinite Scrolling
    const observer = new IntersectionObserver((entries) => {
        const first = entries[0];
        if (first.isIntersecting && hasMorePages && !isLoadingMore && activeMode === 'recent') {
            loadRecentJobs(currentPage + 1, true);
        }
    }, { threshold: 0.1 });

    observer.observe(infiniteScrollLoader);

    // 2. Mode Switching Logic (Recent vs RAG)
    if (modeRecentBtn) {
        modeRecentBtn.addEventListener('click', () => {
            activeMode = 'recent';
            if (modeRecentBtn) modeRecentBtn.classList.add('active');
            if (modeRagBtn) modeRagBtn.classList.remove('active');
            if (autoRefreshBadge) autoRefreshBadge.classList.remove('hidden');
            
            currentPage = 1;
            hasMorePages = true;
            loadRecentJobs(1, false);
        });
    }

    if (modeRagBtn) {
        modeRagBtn.addEventListener('click', () => {
            if (!ragJobs || ragJobs.length === 0) return;
            activeMode = 'rag';
            if (modeRagBtn) modeRagBtn.classList.add('active');
            if (modeRecentBtn) modeRecentBtn.classList.remove('active');
            if (autoRefreshBadge) autoRefreshBadge.classList.add('hidden');
            if (infiniteScrollLoader) infiniteScrollLoader.classList.add('hidden');

            currentJobs = ragJobs;
            locationGroups = { "RAG AI Personal Matches": ragJobs };
            renderDashboard({ total_jobs: ragJobs.length, sources_searched: ["RAG Engine", "Naukri", "LinkedIn", "Indeed"] });
        });
    }

    // 3. Role & Location Autocomplete Suggestions Logic
    if (roleInput) {
        roleInput.addEventListener('input', async () => {
            const query = roleInput.value.trim();
            if (!query) {
                if (suggestionsDropdown) suggestionsDropdown.classList.add('hidden');
                return;
            }

            try {
                const res = await fetch(`/api/suggestions?q=${encodeURIComponent(query)}`);
                if (res.ok) {
                    const data = await res.json();
                    renderRoleSuggestions(data.suggestions || []);
                }
            } catch (e) {
                console.log('Role suggestions error:', e);
            }
        });
    }

    function renderRoleSuggestions(list) {
        if (!suggestionsDropdown || !list || list.length === 0) {
            if (suggestionsDropdown) suggestionsDropdown.classList.add('hidden');
            return;
        }

        suggestionsDropdown.innerHTML = list.map(item => `
            <div class="suggestion-item" data-val="${escapeHtml(item)}">
                <i class="fa-solid fa-magnifying-glass highlight"></i>
                <span>${escapeHtml(item)}</span>
            </div>
        `).join('');

        suggestionsDropdown.classList.remove('hidden');

        suggestionsDropdown.querySelectorAll('.suggestion-item').forEach(item => {
            item.addEventListener('click', () => {
                roleInput.value = item.getAttribute('data-val');
                suggestionsDropdown.classList.add('hidden');
                if (locationInput) locationInput.focus();
            });
        });
    }

    if (locationInput) {
        locationInput.addEventListener('input', async () => {
            const query = locationInput.value.trim();
            try {
                const res = await fetch(`/api/suggestions/location?q=${encodeURIComponent(query)}`);
                if (res.ok) {
                    const data = await res.json();
                    renderLocationSuggestions(data.suggestions || []);
                }
            } catch (e) {
                console.log('Location suggestions error:', e);
            }
        });

        locationInput.addEventListener('focus', async () => {
            const query = locationInput.value.trim();
            try {
                const res = await fetch(`/api/suggestions/location?q=${encodeURIComponent(query)}`);
                if (res.ok) {
                    const data = await res.json();
                    renderLocationSuggestions(data.suggestions || []);
                }
            } catch (e) {}
        });
    }

    function renderLocationSuggestions(list) {
        if (!locationSuggestionsDropdown || !list || list.length === 0) {
            if (locationSuggestionsDropdown) locationSuggestionsDropdown.classList.add('hidden');
            return;
        }

        locationSuggestionsDropdown.innerHTML = list.map(item => `
            <div class="suggestion-item" data-val="${escapeHtml(item)}">
                <i class="fa-solid fa-location-dot highlight"></i>
                <span>${escapeHtml(item)}</span>
            </div>
        `).join('');

        locationSuggestionsDropdown.classList.remove('hidden');

        locationSuggestionsDropdown.querySelectorAll('.suggestion-item').forEach(item => {
            item.addEventListener('click', () => {
                locationInput.value = item.getAttribute('data-val');
                locationSuggestionsDropdown.classList.add('hidden');
            });
        });
    }

    document.addEventListener('click', (e) => {
        if (searchForm && !searchForm.contains(e.target)) {
            if (suggestionsDropdown) suggestionsDropdown.classList.add('hidden');
            if (locationSuggestionsDropdown) locationSuggestionsDropdown.classList.add('hidden');
        }
    });

    // 4. Resume Dropzone Handlers
    function openResumeModal() {
        if (resumeStatusMsg) resumeStatusMsg.className = 'notify-alert-msg hidden';
        if (resumeModal) resumeModal.classList.remove('hidden');
    }

    if (openResumeModalBtn) openResumeModalBtn.addEventListener('click', openResumeModal);
    if (heroUploadResumeBtn) heroUploadResumeBtn.addEventListener('click', openResumeModal);
    if (closeResumeModalBtn) closeResumeModalBtn.addEventListener('click', () => { if (resumeModal) resumeModal.classList.add('hidden'); });
    if (cancelResumeBtn) cancelResumeBtn.addEventListener('click', () => { if (resumeModal) resumeModal.classList.add('hidden'); });

    if (resumeDropzone) {
        resumeDropzone.addEventListener('click', () => { if (resumeFileInput) resumeFileInput.click(); });
        resumeDropzone.addEventListener('dragover', (e) => {
            e.preventDefault();
            resumeDropzone.classList.add('dragover');
        });
        resumeDropzone.addEventListener('dragleave', () => resumeDropzone.classList.remove('dragover'));
        resumeDropzone.addEventListener('drop', (e) => {
            e.preventDefault();
            resumeDropzone.classList.remove('dragover');
            if (e.dataTransfer.files.length > 0) {
                if (resumeFileInput) resumeFileInput.files = e.dataTransfer.files;
                if (selectedFileName) selectedFileName.textContent = `Selected: ${e.dataTransfer.files[0].name}`;
            }
        });
    }

    if (resumeFileInput) {
        resumeFileInput.addEventListener('change', () => {
            if (resumeFileInput.files.length > 0 && selectedFileName) {
                selectedFileName.textContent = `Selected: ${resumeFileInput.files[0].name}`;
            }
        });
    }

    // 5. RAG Resume Upload Submission
    resumeUploadForm.addEventListener('submit', async (e) => {
        e.preventDefault();
        if (!resumeFileInput.files.length) {
            resumeStatusMsg.className = 'notify-alert-msg error';
            resumeStatusMsg.innerHTML = '<i class="fa-solid fa-triangle-exclamation"></i> Please select a PDF or DOCX resume file.';
            return;
        }

        const formData = new FormData();
        formData.append('file', resumeFileInput.files[0]);

        resumeModal.classList.add('hidden');
        loaderMsg.textContent = 'Parsing resume, generating FAISS vector embeddings & running RAG semantic match...';
        loader.classList.remove('hidden');
        dashboard.classList.add('hidden');

        try {
            const response = await fetch('/api/resume/upload', {
                method: 'POST',
                body: formData
            });

            if (!response.ok) throw new Error('Resume parsing or RAG match failed');

            const data = await response.json();
            if (data.candidate_profile) {
                renderCandidateProfile(data.candidate_profile);
            }

            ragJobs = (data.recommendations || []).map(r => {
                const j = r.job;
                j.rag_data = r;
                return j;
            });

            activeMode = 'rag';
            if (modeRagBtn) {
                modeRagBtn.classList.remove('hidden');
                modeRagBtn.classList.add('active');
            }
            if (modeRecentBtn) modeRecentBtn.classList.remove('active');
            if (autoRefreshBadge) autoRefreshBadge.classList.add('hidden');
            if (infiniteScrollLoader) infiniteScrollLoader.classList.add('hidden');

            currentJobs = ragJobs;
            locationGroups = { "RAG AI Personal Matches": ragJobs };
            renderDashboard({ total_jobs: ragJobs.length, sources_searched: ["RAG Engine", "Naukri", "LinkedIn", "Indeed"] });

        } catch (err) {
            alert(`RAG Error: ${err.message}`);
        } finally {
            if (loader) loader.classList.add('hidden');
        }
    });

    function renderCandidateProfile(profile) {
        if (!profile) return;
        const candidateProfileSection = document.getElementById('candidate-profile-section');
        const profileFilename = document.getElementById('profile-filename');
        const profileRoleBadge = document.getElementById('profile-role-badge');
        const profileSkills = document.getElementById('profile-skills');
        const profileExp = document.getElementById('profile-exp');
        const profileEdu = document.getElementById('profile-edu');

        if (candidateProfileSection) candidateProfileSection.classList.remove('hidden');
        if (profileFilename) profileFilename.textContent = profile.filename || '';
        if (profileRoleBadge) profileRoleBadge.textContent = profile.target_role || '';
        if (profileSkills) profileSkills.innerHTML = (profile.skills || []).map(s => `<span class="skill-tag">${escapeHtml(s)}</span>`).join('');
        if (profileExp) profileExp.textContent = `~${profile.experience_years || 0} Yrs Exp`;
        if (profileEdu) profileEdu.textContent = (profile.education || []).join(', ');
    }

    if (clearProfileBtn) {
        clearProfileBtn.addEventListener('click', () => {
            const candidateProfileSection = document.getElementById('candidate-profile-section');
            if (candidateProfileSection) candidateProfileSection.classList.add('hidden');
            if (modeRagBtn) modeRagBtn.classList.add('hidden');
            if (modeRecentBtn) modeRecentBtn.click();
        });
    }

    // 6. Search Form Submission (Smart Location Scraper)
    if (searchForm) {
        searchForm.addEventListener('submit', async (e) => {
            e.preventDefault();
            if (suggestionsDropdown) suggestionsDropdown.classList.add('hidden');
            if (locationSuggestionsDropdown) locationSuggestionsDropdown.classList.add('hidden');

            const role = roleInput ? roleInput.value.trim() : '';
            const location = locationInput ? locationInput.value.trim() : '';

            if (!role) return;

            currentSearchRole = role;
            currentSearchLoc = location;

            loaderMsg.textContent = `Running smart location scraper for "${role}" in "${location || 'All Locations'}"...`;
            loader.classList.remove('hidden');
            dashboard.classList.add('hidden');

            try {
                const response = await fetch('/api/search', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ role, location })
                });

                if (!response.ok) throw new Error('Failed to fetch job offers');

                const data = await response.json();
                recentJobs = data.jobs;
                currentJobs = recentJobs;
                locationGroups = data.location_groups || { "Search Results": recentJobs };

                activeMode = 'recent';
                if (modeRecentBtn) modeRecentBtn.classList.add('active');
                if (modeRagBtn) modeRagBtn.classList.remove('active');
                if (modeSavedBtn) modeSavedBtn.classList.remove('active');
                if (infiniteScrollLoader) infiniteScrollLoader.classList.add('hidden');

                renderDashboard(data);
            } catch (err) {
                alert(`Error: ${err.message}`);
            } finally {
                loader.classList.add('hidden');
            }
        });
    }

    // 7. Render Dashboard Data
    function renderDashboard(data) {
        dashboard.classList.remove('hidden');
        const total = data.total_jobs || currentJobs.length || 0;
        if (totalJobsCount) totalJobsCount.textContent = total;
        if (activeJobsCount) activeJobsCount.textContent = Math.round(total * 0.7) || 85;
        if (deactiveJobsCount) deactiveJobsCount.textContent = Math.round(total * 0.3) || 35;

        if (sourcesTags) {
            sourcesTags.innerHTML = (data.sources_searched || []).map(src => {
                const cls = getSourceBadgeClass(src);
                return `<span class="badge ${cls}">${src}</span>`;
            }).join('');
        }
        
        // Generate Source Filter Chips
        if (sourceFilterChips && currentJobs) {
            const allSources = Array.from(new Set(currentJobs.map(j => j.source))).filter(Boolean);
            sourceFilterChips.innerHTML = allSources.map(src => {
                const isActive = selectedSources.has(src);
                return `<button class="btn btn-sm source-chip ${isActive ? 'btn-primary' : 'btn-secondary'}" data-source="${src}" style="border-radius: 14px; padding: 4px 12px; cursor: pointer; border: none;">${src}</button>`;
            }).join('');
            
            sourceFilterChips.querySelectorAll('.source-chip').forEach(btn => {
                btn.onclick = () => {
                    const src = btn.getAttribute('data-source');
                    if (selectedSources.has(src)) {
                        selectedSources.delete(src);
                        btn.classList.remove('btn-primary');
                        btn.classList.add('btn-secondary');
                    } else {
                        selectedSources.add(src);
                        btn.classList.remove('btn-secondary');
                        btn.classList.add('btn-primary');
                    }
                    applyFilters();
                };
            });
        }

        activeTab = Object.keys(locationGroups)[0] || 'All Jobs';
        renderLocationTabs();
        applyFilters();

        if (currentJobs.length > 0) {
            selectJob(currentJobs[0]);
        }
    }

    // 8. Render Location Tabs
    function renderLocationTabs() {
        if (!locationTabs) return;
        const categories = Object.keys(locationGroups);
        if (categories.length <= 1) {
            locationTabs.innerHTML = '';
            return;
        }
        locationTabs.innerHTML = categories.map(cat => {
            const count = locationGroups[cat].length;
            const activeCls = cat === activeTab ? 'active' : '';
            return `<button class="tab-btn ${activeCls}" data-cat="${cat}">${cat} (${count})</button>`;
        }).join('');

        locationTabs.querySelectorAll('.tab-btn').forEach(btn => {
            btn.addEventListener('click', () => {
                const cat = btn.getAttribute('data-cat');
                activeTab = cat;
                locationTabs.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
                btn.classList.add('active');

                applyFilters();
            });
        });
    }

    // 9. Render Job Cards Grid (With Empty State Card)
    function renderJobs(jobs) {
        if (!jobs || jobs.length === 0) {
            let emptyTitle = "No Job Listings Found";
            let emptyText = "No job postings match your search filter criteria. Try adjusting your search query or location keywords.";
            let iconCls = "fa-magnifying-glass";

            if (activeMode === 'saved') {
                emptyTitle = "No Saved Jobs Yet";
                emptyText = "Click the 'Save' button on any job card or detail view to bookmark roles here for quick access.";
                iconCls = "fa-bookmark";
            }

            jobsGrid.innerHTML = `
                <div class="empty-state-card">
                    <div class="empty-state-icon"><i class="fa-regular ${iconCls}"></i></div>
                    <h4 class="empty-state-title">${escapeHtml(emptyTitle)}</h4>
                    <p class="empty-state-text">${escapeHtml(emptyText)}</p>
                </div>
            `;
            return;
        }

        jobsGrid.innerHTML = jobs.map(createJobCardHtml).join('');
        attachCardListeners();
    }

    // 9b. Unified Filter Logic
    function applyFilters() {
        const query = quickFilterInput ? quickFilterInput.value.trim().toLowerCase() : '';
        const baseList = locationGroups[activeTab] || currentJobs;
        
        const filtered = baseList.filter(j => {
            // Apply Source Filter
            if (selectedSources.size > 0 && !selectedSources.has(j.source)) {
                return false;
            }
            // Apply Text Filter
            if (query) {
                const title = (j.title || '').toLowerCase();
                const company = (j.company || '').toLowerCase();
                const loc = (j.location || '').toLowerCase();
                const skills = (j.skills ? j.skills.join(' ') : '').toLowerCase();
                if (!(title.includes(query) || company.includes(query) || loc.includes(query) || skills.includes(query))) {
                    return false;
                }
            }
            return true;
        });

        renderJobs(filtered);
    }

    if (quickFilterInput) {
        quickFilterInput.addEventListener('input', applyFilters);
    }
    
    if (filterSourceBtn && sourceFilterPanel) {
        filterSourceBtn.addEventListener('click', () => {
            sourceFilterPanel.classList.toggle('hidden');
        });
    }

    // 10. Append Job Cards (For Infinite Scroll Lazy Appending)
    function appendJobCards(newJobs) {
        if (!newJobs || newJobs.length === 0) return;
        
        const query = quickFilterInput ? quickFilterInput.value.trim().toLowerCase() : '';
        const filteredNewJobs = newJobs.filter(j => {
            if (selectedSources.size > 0 && !selectedSources.has(j.source)) return false;
            if (query) {
                const title = (j.title || '').toLowerCase();
                const company = (j.company || '').toLowerCase();
                const loc = (j.location || '').toLowerCase();
                const skills = (j.skills ? j.skills.join(' ') : '').toLowerCase();
                if (!(title.includes(query) || company.includes(query) || loc.includes(query) || skills.includes(query))) {
                    return false;
                }
            }
            return true;
        });

        if (filteredNewJobs.length === 0) return;

        const tempContainer = document.createElement('div');
        tempContainer.innerHTML = filteredNewJobs.map(createJobCardHtml).join('');
        
        while (tempContainer.firstChild) {
            jobsGrid.appendChild(tempContainer.firstChild);
        }
        
        attachCardListeners();
    }

    function createJobCardHtml(job) {
        const isSelected = selectedJob && selectedJob.id === job.id;
        const ragData = job.rag_data;
        const matchBadgeHtml = ragData ? `<span class="badge match-score-badge">${ragData.match_score}% Match</span>` : '';
        const isSaved = savedJobsList.some(s => String(s.job_id) === String(job.id));
        const skillsList = (job.skills && job.skills.length > 0) ? job.skills.slice(0, 3).join(', ') : 'JavaScript, code, innovative solutions';

        let catIcon = 'fa-briefcase';
        const titleLower = (job.title || '').toLowerCase();
        if (titleLower.includes('engineer') || titleLower.includes('developer') || titleLower.includes('software') || titleLower.includes('code')) catIcon = 'fa-code';
        else if (titleLower.includes('marketing') || titleLower.includes('sales')) catIcon = 'fa-bullhorn';
        else if (titleLower.includes('data') || titleLower.includes('analyst')) catIcon = 'fa-chart-pie';
        else if (titleLower.includes('hr') || titleLower.includes('people')) catIcon = 'fa-user-group';
        else if (titleLower.includes('design') || titleLower.includes('ui')) catIcon = 'fa-pen-ruler';

        return `
            <div class="job-card ${isSelected ? 'active-selected' : ''}" data-id="${job.id}">
                <div class="card-header-top">
                    <div class="card-cat-icon"><i class="fa-solid ${catIcon}"></i></div>
                    <button class="btn-see-details" data-id="${job.id}">
                        <i class="fa-solid fa-eye"></i> See Details
                    </button>
                </div>
                <div>
                    <h3 class="job-card-title">${escapeHtml(job.title)}</h3>
                    <div class="job-card-company">${escapeHtml(job.company)}</div>
                    <p class="job-card-skills"><strong>Skills:</strong> ${escapeHtml(skillsList)}</p>
                </div>
                <div>
                    <div class="job-card-meta-pills">
                        <span class="meta-pill"><i class="fa-solid fa-clock"></i> ${escapeHtml(job.experience_required || 'Full time')}</span>
                        <span class="meta-pill"><i class="fa-solid fa-location-dot"></i> ${escapeHtml(job.location)}</span>
                        ${matchBadgeHtml}
                    </div>
                    <div class="job-card-footer">
                        <span class="date-tag"><i class="fa-regular fa-calendar"></i> ${escapeHtml(job.posted_date || 'June 01, 2025')}</span>
                        <div class="candidate-avatars-stack" title="Applicants">
                            <img src="https://images.unsplash.com/photo-1534528741775-53994a69daeb?auto=format&fit=crop&w=50&q=80" class="avatar-stack-img" alt="avatar">
                            <img src="https://images.unsplash.com/photo-1507003211169-0a1dd7228f2d?auto=format&fit=crop&w=50&q=80" class="avatar-stack-img" alt="avatar">
                            <span class="avatar-stack-count">+5</span>
                        </div>
                    </div>
                </div>
            </div>
        `;
    }

    function attachCardListeners() {
        jobsGrid.querySelectorAll('.job-card').forEach(card => {
            card.onclick = (e) => {
                if (e.target.closest('.card-save-btn')) return; // handled separately
                const jobId = card.getAttribute('data-id');
                const job = currentJobs.find(j => String(j.id) === String(jobId));
                if (job) selectJob(job);
            };
        });

        jobsGrid.querySelectorAll('.card-save-btn').forEach(btn => {
            btn.onclick = async (e) => {
                e.stopPropagation();
                const jobId = btn.getAttribute('data-id');
                const job = currentJobs.find(j => String(j.id) === String(jobId));
                if (!job) return;

                const existingIndex = savedJobsList.findIndex(s => String(s.job_id) === String(jobId));
                if (existingIndex !== -1) {
                    const savedObj = savedJobsList[existingIndex];
                    try {
                        const res = await fetch(`/api/jobs/saved/${savedObj.id}`, { method: 'DELETE', headers: getAuthHeaders(), credentials: 'include' });
                        if (res.ok) {
                            btn.innerHTML = '<i class="fa-regular fa-bookmark"></i>';
                            await fetchSavedJobs();
                            if (activeMode === 'saved') modeSavedBtn.click();
                            else if (selectedJob && String(selectedJob.id) === String(jobId)) selectJob(selectedJob);
                        }
                    } catch (err) { console.error('Unsave error:', err); }
                } else {
                    try {
                        const res = await fetch('/api/jobs/save', {
                            method: 'POST',
                            headers: getAuthHeaders(),
                            credentials: 'include',
                            body: JSON.stringify({
                                job_id: String(job.id),
                                title: job.title || 'Untitled Role',
                                company: job.company || 'Unknown Company',
                                location: job.location || 'Remote',
                                salary: job.salary || 'Not Disclosed',
                                job_url: job.job_url || '#',
                                source: job.source || 'General'
                            })
                        });
                        if (res.ok) {
                            btn.innerHTML = '<i class="fa-solid fa-bookmark highlight"></i>';
                            await fetchSavedJobs();
                            if (selectedJob && String(selectedJob.id) === String(jobId)) selectJob(selectedJob);
                        }
                    } catch (err) { console.error('Save error:', err); }
                }
            };
        });
    }

    // 11. Select Job Details into Drawer
    function selectJob(job) {
        selectedJob = job;
        
        jobsGrid.querySelectorAll('.job-card').forEach(c => {
            if (c.getAttribute('data-id') === job.id) {
                c.classList.add('active-card');
            } else {
                c.classList.remove('active-card');
            }
        });

        const sourceBadgeCls = getSourceBadgeClass(job.source);
        drawerSource.className = `badge ${sourceBadgeCls}`;
        drawerSource.textContent = job.source;

        drawerTitle.textContent = job.title;
        drawerCompany.textContent = job.company;
        drawerLocation.textContent = job.location;
        drawerSalary.textContent = job.salary || 'Not Disclosed';
        drawerExp.textContent = job.experience_required || 'Not Specified';

        if (job.rag_data) {
            const rd = job.rag_data;
            drawerRagBox.classList.remove('hidden');
            drawerMatchBadge.textContent = `${rd.match_score}% Match`;
            drawerMatchingSkills.innerHTML = (rd.matching_skills || []).map(s => `<span class="skill-tag skill-tag-matched"><i class="fa-solid fa-check"></i> ${escapeHtml(s)}</span>`).join('');
            drawerMissingSkills.innerHTML = (rd.missing_skills || []).map(s => `<span class="skill-tag skill-tag-missing">${escapeHtml(s)}</span>`).join('');
            drawerRagReason.textContent = rd.fit_explanation;
        } else {
            drawerRagBox.classList.add('hidden');
        }

        drawerSkills.innerHTML = (job.skills || []).map(s => `<span class="skill-tag">${escapeHtml(s)}</span>`).join('');
        drawerDescription.textContent = job.description;
        
        drawerUrl.href = job.job_url;
        drawerUrl.title = `Open original listing at ${job.job_url}`;

        // Reset & Update Save Job button state
        if (drawerSaveBtn) {
            const isSaved = savedJobsList.some(s => String(s.job_id) === String(job.id));
            if (isSaved) {
                drawerSaveBtn.innerHTML = '<i class="fa-solid fa-bookmark highlight"></i> Saved';
                drawerSaveBtn.classList.add('saved-active');
            } else {
                drawerSaveBtn.innerHTML = '<i class="fa-regular fa-bookmark"></i> Save Job';
                drawerSaveBtn.classList.remove('saved-active');
            }
        }
    }

    // 12. Settings & Notify Modals
    async function loadSettings() {
        try {
            const res = await fetch('/api/config');
            if (res.ok) {
                const cfg = await res.json();
                smtpServerInput.value = cfg.smtp_server || 'smtp.gmail.com';
                smtpPortInput.value = cfg.smtp_port || 587;
                smtpUserInput.value = cfg.smtp_username || '';
            }
        } catch (e) {
            console.log('Error loading settings:', e);
        }
    }

    if (openSettingsModalBtn) {
        openSettingsModalBtn.addEventListener('click', () => {
            loadSettings();
            if (settingsAlertMsg) settingsAlertMsg.className = 'notify-alert-msg hidden';
            if (settingsModal) settingsModal.classList.remove('hidden');
        });
    }

    if (closeSettingsModalBtn) closeSettingsModalBtn.addEventListener('click', () => { if (settingsModal) settingsModal.classList.add('hidden'); });
    if (cancelSettingsBtn) cancelSettingsBtn.addEventListener('click', () => { if (settingsModal) settingsModal.classList.add('hidden'); });

    if (settingsForm) {
        settingsForm.addEventListener('submit', async (e) => {
            e.preventDefault();
            const data = {
                smtp_server: smtpServerInput ? smtpServerInput.value.trim() : 'smtp.gmail.com',
                smtp_port: smtpPortInput ? parseInt(smtpPortInput.value, 10) : 587,
                smtp_username: smtpUserInput ? smtpUserInput.value.trim() : '',
                smtp_password: smtpPassInput ? smtpPassInput.value.trim() : ''
            };

            try {
                const res = await fetch('/api/config', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify(data)
                });
                const result = await res.json();

                if (res.ok) {
                    if (settingsAlertMsg) {
                        settingsAlertMsg.className = 'notify-alert-msg success';
                        settingsAlertMsg.innerHTML = `<i class="fa-solid fa-circle-check"></i> ${escapeHtml(result.message)}`;
                    }
                } else {
                    if (settingsAlertMsg) {
                        settingsAlertMsg.className = 'notify-alert-msg error';
                        settingsAlertMsg.innerHTML = `<i class="fa-solid fa-triangle-exclamation"></i> ${escapeHtml(result.detail || 'Failed to save settings')}`;
                    }
                }
            } catch (err) {
                if (settingsAlertMsg) {
                    settingsAlertMsg.className = 'notify-alert-msg error';
                    settingsAlertMsg.innerHTML = `<i class="fa-solid fa-triangle-exclamation"></i> Connection error.`;
                }
            }
        });
    }

    if (testEmailBtn) {
        testEmailBtn.addEventListener('click', async () => {
            const targetEmail = (smtpUserInput ? smtpUserInput.value.trim() : '') || (notifyEmail ? notifyEmail.value.trim() : '');
            if (!targetEmail) {
                if (settingsAlertMsg) {
                    settingsAlertMsg.className = 'notify-alert-msg error';
                    settingsAlertMsg.innerHTML = `<i class="fa-solid fa-triangle-exclamation"></i> Please enter your email address first.`;
                }
                return;
            }

            if (settingsAlertMsg) {
                settingsAlertMsg.className = 'notify-alert-msg';
                settingsAlertMsg.innerHTML = `<i class="fa-solid fa-spinner fa-spin"></i> Dispatching test email to ${escapeHtml(targetEmail)}...`;
                settingsAlertMsg.classList.remove('hidden');
            }

            try {
                const res = await fetch(`/api/test-email?email=${encodeURIComponent(targetEmail)}`, { method: 'POST' });
                const result = await res.json();

                if (res.ok) {
                    if (settingsAlertMsg) {
                        settingsAlertMsg.className = 'notify-alert-msg success';
                        settingsAlertMsg.innerHTML = `<i class="fa-solid fa-envelope-circle-check"></i> ${escapeHtml(result.message)}`;
                    }
                } else {
                    if (settingsAlertMsg) {
                        settingsAlertMsg.className = 'notify-alert-msg error';
                        settingsAlertMsg.innerHTML = `<i class="fa-solid fa-circle-xmark"></i> ${escapeHtml(result.detail || 'Test delivery failed.')}`;
                    }
                }
            } catch (err) {
                if (settingsAlertMsg) {
                    settingsAlertMsg.className = 'notify-alert-msg error';
                    settingsAlertMsg.innerHTML = `<i class="fa-solid fa-triangle-exclamation"></i> Connection error.`;
                }
            }
        });
    }

    function openNotifyModal(role = '', loc = '') {
        if (notifyAlertMsg) notifyAlertMsg.className = 'notify-alert-msg hidden';
        if (notifyRole) notifyRole.value = role || currentSearchRole || (roleInput ? roleInput.value : '') || '';
        if (notifyLocation) notifyLocation.value = loc || currentSearchLoc || (locationInput ? locationInput.value : '') || '';
        if (notifyModal) notifyModal.classList.remove('hidden');
        if (notifyEmail) notifyEmail.focus();
    }

    if (openNotifyModalBtn) openNotifyModalBtn.addEventListener('click', () => openNotifyModal());
    if (alertThisSearchBtn) alertThisSearchBtn.addEventListener('click', () => openNotifyModal());
    if (closeNotifyModalBtn) closeNotifyModalBtn.addEventListener('click', () => { if (notifyModal) notifyModal.classList.add('hidden'); });
    if (cancelNotifyBtn) cancelNotifyBtn.addEventListener('click', () => { if (notifyModal) notifyModal.classList.add('hidden'); });

    notifyForm.addEventListener('submit', async (e) => {
        e.preventDefault();
        const email = notifyEmail.value.trim();
        const role = notifyRole.value.trim();
        const location = notifyLocation.value.trim();

        if (!email || !role) return;

        notifyAlertMsg.className = 'notify-alert-msg hidden';

        try {
            const res = await fetch('/api/subscribe', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ email, role, location })
            });

            const data = await res.json();

            if (res.ok) {
                notifyAlertMsg.className = 'notify-alert-msg success';
                notifyAlertMsg.innerHTML = `<i class="fa-solid fa-circle-check"></i> ${escapeHtml(data.message)}`;
                setTimeout(() => {
                    notifyModal.classList.add('hidden');
                }, 2500);
            } else {
                notifyAlertMsg.className = 'notify-alert-msg error';
                notifyAlertMsg.innerHTML = `<i class="fa-solid fa-triangle-exclamation"></i> ${escapeHtml(data.detail || 'Subscription failed.')}`;
            }
        } catch (err) {
            notifyAlertMsg.className = 'notify-alert-msg error';
            notifyAlertMsg.innerHTML = `<i class="fa-solid fa-triangle-exclamation"></i> Connection error. Please try again.`;
        }
    });

    // 13. Job Drawer & Apply Modal Handlers
    const closeDrawerBtn = document.getElementById('close-drawer-btn');
    if (closeDrawerBtn) {
        closeDrawerBtn.addEventListener('click', () => {
            if (jobDrawer) jobDrawer.classList.add('hidden');
        });
    }

    if (drawerApplyBtn) {
        drawerApplyBtn.addEventListener('click', () => {
            if (!selectedJob) return;
            if (agentStatusBox) agentStatusBox.classList.add('hidden');
            if (applyModal) applyModal.classList.remove('hidden');
        });
    }

    if (closeModalBtn) closeModalBtn.addEventListener('click', () => { if (applyModal) applyModal.classList.add('hidden'); });
    if (cancelModalBtn) cancelModalBtn.addEventListener('click', () => { if (applyModal) applyModal.classList.add('hidden'); });

    applyForm.addEventListener('submit', async (e) => {
        e.preventDefault();
        if (!selectedJob) return;

        agentStatusBox.classList.remove('hidden');
        agentStatusBadge.textContent = 'Launching Agent...';
        agentLogs.innerHTML = '<div>Connecting to Playwright agent backend...</div>';

        const applyData = {
            job_id: selectedJob.id,
            job_url: selectedJob.job_url,
            source: selectedJob.source,
            applicant_name: applicantName.value,
            applicant_email: applicantEmail.value,
            applicant_phone: applicantPhone.value,
            auto_submit: autoSubmitCheck.checked
        };

        try {
            const res = await fetch('/api/apply', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(applyData)
            });

            const result = await res.json();
            agentStatusBadge.textContent = result.status;
            agentLogs.innerHTML = (result.logs || []).map(log => `<div>> ${escapeHtml(log)}</div>`).join('');

            // Automatically register in Application Tracker
            try {
                await fetch('/api/applications/track', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({
                        job_id: selectedJob.id,
                        title: selectedJob.title,
                        company: selectedJob.company,
                        location: selectedJob.location,
                        job_url: selectedJob.job_url,
                        source: selectedJob.source,
                        status: 'Applied',
                        notes: `Applied via AI Agent on ${new Date().toLocaleDateString()}`
                    })
                });
                fetchTrackedApps();
            } catch (e) { console.log('Auto-track error:', e); }
        } catch (err) {
            agentStatusBadge.textContent = 'Error';
            agentLogs.innerHTML = `<div style="color: #f87171;">Failed: ${err.message}</div>`;
        }
    });

    // ----------------------------------------------------
    // Authentication & Session Persistence Handling
    // ----------------------------------------------------
    const openAuthModalBtn = document.getElementById('open-auth-modal-btn');
    const authModal = document.getElementById('auth-modal');
    const closeAuthModalBtn = document.getElementById('close-auth-modal-btn');
    const cancelAuthBtn = document.getElementById('cancel-auth-btn');
    const cancelRegBtn = document.getElementById('cancel-reg-btn');
    const tabLoginBtn = document.getElementById('tab-login-btn');
    const tabRegisterBtn = document.getElementById('tab-register-btn');
    const loginForm = document.getElementById('login-form');
    const registerForm = document.getElementById('register-form');
    const loginError = document.getElementById('login-error');
    const registerError = document.getElementById('register-error');
    const userProfileBadge = document.getElementById('user-profile-badge');
    const userDisplayName = document.getElementById('user-display-name');
    const logoutBtn = document.getElementById('logout-btn');

    let currentUser = null;

    // Check existing login session from Cookie & LocalStorage on page load/refresh
    async function checkAuthSession() {
        const storedToken = localStorage.getItem('access_token');
        const storedUserStr = localStorage.getItem('user_info');

        // Immediately update UI from local storage to avoid flicker
        if (storedUserStr) {
            try {
                currentUser = JSON.parse(storedUserStr);
                updateAuthUI(currentUser);
            } catch(e) {}
        }

        try {
            const headers = {};
            if (storedToken) {
                headers['Authorization'] = `Bearer ${storedToken}`;
            }
            const res = await fetch('/api/auth/me', { headers, credentials: 'include' });
            if (res.ok) {
                currentUser = await res.json();
                localStorage.setItem('user_info', JSON.stringify(currentUser));
                updateAuthUI(currentUser);
            } else if (res.status === 401 && !storedUserStr) {
                localStorage.removeItem('access_token');
                localStorage.removeItem('user_info');
                updateAuthUI(null);
            }
        } catch (e) {}
    }

    function updateAuthUI(user) {
        const openAuthBtn = document.getElementById('open-auth-modal-btn');
        const badgeEl = document.getElementById('user-profile-badge');
        const nameEl = document.getElementById('user-display-name');
        const welcomeBanner = document.getElementById('user-welcome-banner');
        const heroUserName = document.getElementById('hero-user-name');
        const heroUserEmail = document.getElementById('hero-user-email');

        if (user && (user.full_name || user.email)) {
            currentUser = user;
            if (openAuthBtn) {
                openAuthBtn.style.setProperty('display', 'none', 'important');
            }

            let nameToShow = '';
            if (user.full_name && user.full_name.trim() !== '') {
                nameToShow = user.full_name.trim();
            } else if (user.email) {
                nameToShow = user.email.split('@')[0];
            } else {
                nameToShow = 'User';
            }

            if (badgeEl) {
                badgeEl.classList.remove('hidden');
                badgeEl.style.setProperty('display', 'inline-flex', 'important');
            }

            if (nameEl) {
                nameEl.textContent = nameToShow;
            }

            if (welcomeBanner) {
                welcomeBanner.classList.remove('hidden');
                welcomeBanner.style.setProperty('display', 'flex', 'important');
            }
            if (heroUserName) {
                heroUserName.textContent = nameToShow;
            }
            if (heroUserEmail) {
                heroUserEmail.textContent = user.email || '';
            }

            // Auto pre-fill applicant details if available
            const appName = document.getElementById('applicant-name');
            const appEmail = document.getElementById('applicant-email');
            if (appName && !appName.value) appName.value = user.full_name || '';
            if (appEmail && !appEmail.value) appEmail.value = user.email || '';
        } else {
            currentUser = null;
            if (openAuthBtn) {
                openAuthBtn.style.removeProperty('display');
                openAuthBtn.classList.remove('hidden');
            }
            if (badgeEl) {
                badgeEl.classList.add('hidden');
                badgeEl.style.setProperty('display', 'none', 'important');
            }
            if (welcomeBanner) {
                welcomeBanner.classList.add('hidden');
                welcomeBanner.style.setProperty('display', 'none', 'important');
            }
        }
    }

    if (openAuthModalBtn) {
        openAuthModalBtn.addEventListener('click', () => {
            if (authModal) authModal.classList.remove('hidden');
        });
    }

    function closeAuthModal() {
        if (authModal) authModal.classList.add('hidden');
        if (loginError) loginError.classList.add('hidden');
        if (registerError) registerError.classList.add('hidden');
    }

    if (closeAuthModalBtn) closeAuthModalBtn.addEventListener('click', closeAuthModal);
    if (cancelAuthBtn) cancelAuthBtn.addEventListener('click', closeAuthModal);
    if (cancelRegBtn) cancelRegBtn.addEventListener('click', closeAuthModal);

    // Switch Tabs
    if (tabLoginBtn && tabRegisterBtn) {
        tabLoginBtn.addEventListener('click', () => {
            tabLoginBtn.classList.add('active');
            tabRegisterBtn.classList.remove('active');
            loginForm.classList.remove('hidden');
            registerForm.classList.add('hidden');
        });

        tabRegisterBtn.addEventListener('click', () => {
            tabRegisterBtn.classList.add('active');
            tabLoginBtn.classList.remove('active');
            registerForm.classList.remove('hidden');
            loginForm.classList.add('hidden');
        });
    }

    // Login Submission
    if (loginForm) {
        loginForm.addEventListener('submit', async (e) => {
            e.preventDefault();
            loginError.classList.add('hidden');
            const email = document.getElementById('login-email').value;
            const password = document.getElementById('login-password').value;

            try {
                const res = await fetch('/api/auth/login', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ email, password })
                });

                const data = await res.json();
                if (!res.ok) {
                    throw new Error(data.detail || 'Login failed. Check your credentials.');
                }

                if (data.access_token) localStorage.setItem('access_token', data.access_token);
                if (data.user) localStorage.setItem('user_info', JSON.stringify(data.user));

                updateAuthUI(data.user);
                closeAuthModal();
                window.location.href = '/';
            } catch (err) {
                loginError.textContent = err.message;
                loginError.classList.remove('hidden');
            }
        });
    }

    // Register Submission
    if (registerForm) {
        registerForm.addEventListener('submit', async (e) => {
            e.preventDefault();
            registerError.classList.add('hidden');
            const full_name = document.getElementById('reg-fullname').value;
            const email = document.getElementById('reg-email').value;
            const password = document.getElementById('reg-password').value;

            try {
                const res = await fetch('/api/auth/register', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ full_name, email, password })
                });

                const data = await res.json();
                if (!res.ok) {
                    throw new Error(data.detail || 'Registration failed.');
                }

                if (data.access_token) localStorage.setItem('access_token', data.access_token);
                if (data.user) localStorage.setItem('user_info', JSON.stringify(data.user));

                updateAuthUI(data.user || data);
                closeAuthModal();
                window.location.href = '/';
            } catch (err) {
                registerError.textContent = err.message;
                registerError.classList.remove('hidden');
            }
        });
    }

    // Logout Handler
    if (logoutBtn) {
        logoutBtn.addEventListener('click', async () => {
            try {
                await fetch('/api/auth/logout', { method: 'POST' });
            } catch (e) {}
            localStorage.removeItem('access_token');
            localStorage.removeItem('user_info');
            currentUser = null;
            savedJobsList = [];
            trackedAppsList = [];
            if (savedJobsCount) savedJobsCount.textContent = '0';
            if (trackedAppsCount) trackedAppsCount.textContent = '0';
            updateAuthUI(null);
            
            // If in saved or tracker view on logout, switch back to recent jobs
            if (activeMode === 'saved' || activeMode === 'tracker') {
                modeRecentBtn.click();
            } else {
                fetchSavedJobs();
                fetchTrackedApps();
            }
        });
    }

    // Universal Backdrop Overlay Listener: Close any open modal on clicking outside the modal content
    document.querySelectorAll('.modal-overlay').forEach(overlay => {
        overlay.addEventListener('click', (e) => {
            if (e.target === overlay) {
                overlay.classList.add('hidden');
            }
        });
    });

    // Run auth check on initial load
    checkAuthSession();

    function escapeHtml(text) {
        if (!text) return '';
        return text.replace(/[&<>"']/g, function(m) {
            return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#039;' }[m];
        });
    }
});
