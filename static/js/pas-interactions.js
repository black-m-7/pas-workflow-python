/**
 * PAS Publication Workflow System - Interactive JavaScript Utilities
 * 
 * This file contains utility functions and enhancements for the PAS system.
 * It works alongside HTMX and Alpine.js to provide enhanced user experience.
 */

// PAS namespace to avoid global pollution
window.PAS = window.PAS || {};

(function(PAS) {
    'use strict';

    // Initialize PAS utilities when DOM is ready
    PAS.init = function() {
        PAS.initFormValidation();
        PAS.initFileUploads();
        PAS.initToasts();
        PAS.initModals();
        PAS.initProgressBars();
        console.log('PAS utilities initialized');
    };

    /**
     * Enhanced form validation with real-time feedback
     */
    PAS.initFormValidation = function() {
        document.querySelectorAll('.pas-form-input, .pas-form-textarea, .pas-form-select').forEach(input => {
            // Real-time validation on blur
            input.addEventListener('blur', function() {
                PAS.validateField(this);
            });

            // Clear validation on focus
            input.addEventListener('focus', function() {
                PAS.clearFieldValidation(this);
            });
        });
    };

    PAS.validateField = function(field) {
        const value = field.value.trim();
        const isRequired = field.hasAttribute('required');
        const fieldType = field.type;
        let isValid = true;
        let message = '';

        // Required field validation
        if (isRequired && !value) {
            isValid = false;
            message = 'This field is required.';
        }

        // Email validation
        if (fieldType === 'email' && value) {
            const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
            if (!emailRegex.test(value)) {
                isValid = false;
                message = 'Please enter a valid email address.';
            }
        }

        // Password validation
        if (field.name === 'password' && value) {
            if (value.length < 8) {
                isValid = false;
                message = 'Password must be at least 8 characters long.';
            }
        }

        // Password confirmation validation
        if (field.name === 'password_confirm') {
            const passwordField = document.querySelector('[name="password"]');
            if (passwordField && value !== passwordField.value) {
                isValid = false;
                message = 'Passwords do not match.';
            }
        }

        PAS.updateFieldValidation(field, isValid, message);
        return isValid;
    };

    PAS.updateFieldValidation = function(field, isValid, message) {
        const fieldGroup = field.closest('.pas-form-group');
        const errorElement = fieldGroup?.querySelector('.field-error');

        // Remove existing validation classes
        field.classList.remove('border-red-500', 'border-green-500');

        if (!isValid) {
            field.classList.add('border-red-500');
            if (errorElement) {
                errorElement.textContent = message;
                errorElement.classList.remove('hidden');
            } else if (fieldGroup) {
                const error = document.createElement('p');
                error.className = 'field-error text-sm text-red-600 mt-1';
                error.textContent = message;
                fieldGroup.appendChild(error);
            }
        } else if (field.value.trim()) {
            field.classList.add('border-green-500');
            if (errorElement) {
                errorElement.classList.add('hidden');
            }
        }
    };

    PAS.clearFieldValidation = function(field) {
        field.classList.remove('border-red-500', 'border-green-500');
        const fieldGroup = field.closest('.pas-form-group');
        const errorElement = fieldGroup?.querySelector('.field-error');
        if (errorElement) {
            errorElement.classList.add('hidden');
        }
    };

    /**
     * Enhanced file upload handling with progress and validation
     */
    PAS.initFileUploads = function() {
        document.querySelectorAll('input[type="file"]').forEach(input => {
            input.addEventListener('change', function() {
                PAS.handleFileUpload(this);
            });
        });
    };

    PAS.handleFileUpload = function(input) {
        const files = input.files;
        const maxSize = 50 * 1024 * 1024; // 50MB
        const allowedTypes = [
            'application/pdf',
            'application/msword',
            'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
            'text/plain'
        ];

        for (let file of files) {
            // File size validation
            if (file.size > maxSize) {
                PAS.showToast('File size must be less than 50MB', 'error');
                input.value = '';
                return;
            }

            // File type validation (for manuscript files)
            if (input.name.includes('manuscript') && !allowedTypes.includes(file.type)) {
                PAS.showToast('Please upload a PDF, Word document, or text file', 'error');
                input.value = '';
                return;
            }
        }

        // Update file name display
        const fileInfo = input.closest('.pas-form-group')?.querySelector('.file-info');
        if (fileInfo && files.length > 0) {
            if (files.length === 1) {
                fileInfo.textContent = `Selected: ${files[0].name} (${PAS.formatFileSize(files[0].size)})`;
            } else {
                fileInfo.textContent = `Selected: ${files.length} files`;
            }
            fileInfo.classList.remove('hidden');
        }
    };

    PAS.formatFileSize = function(bytes) {
        if (bytes === 0) return '0 Bytes';
        const k = 1024;
        const sizes = ['Bytes', 'KB', 'MB', 'GB'];
        const i = Math.floor(Math.log(bytes) / Math.log(k));
        return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
    };

    /**
     * Toast notification system
     */
    PAS.initToasts = function() {
        // Create toast container if it doesn't exist
        if (!document.querySelector('.toast-container')) {
            const container = document.createElement('div');
            container.className = 'toast-container fixed top-4 right-4 z-50 space-y-2';
            document.body.appendChild(container);
        }
    };

    PAS.showToast = function(message, type = 'info', duration = 5000) {
        const container = document.querySelector('.toast-container');
        if (!container) return;

        const toast = document.createElement('div');
        toast.className = `toast transform transition-all duration-300 max-w-sm w-full bg-white shadow-lg rounded-lg pointer-events-auto ring-1 ring-black ring-opacity-5 overflow-hidden`;
        
        const bgColor = {
            'success': 'bg-green-50 border-green-200',
            'error': 'bg-red-50 border-red-200',
            'warning': 'bg-yellow-50 border-yellow-200',
            'info': 'bg-blue-50 border-blue-200'
        }[type] || 'bg-gray-50 border-gray-200';

        const iconColor = {
            'success': 'text-green-400',
            'error': 'text-red-400',
            'warning': 'text-yellow-400',
            'info': 'text-blue-400'
        }[type] || 'text-gray-400';

        const icon = {
            'success': '✓',
            'error': '✕',
            'warning': '⚠',
            'info': 'ℹ'
        }[type] || 'ℹ';

        toast.innerHTML = `
            <div class="p-4 ${bgColor} border">
                <div class="flex items-start">
                    <div class="flex-shrink-0">
                        <span class="inline-flex items-center justify-center h-8 w-8 rounded-full ${iconColor}">
                            ${icon}
                        </span>
                    </div>
                    <div class="ml-3 w-0 flex-1 pt-0.5">
                        <p class="text-sm font-medium text-gray-900">${message}</p>
                    </div>
                    <div class="ml-4 flex-shrink-0 flex">
                        <button class="toast-close bg-white rounded-md inline-flex text-gray-400 hover:text-gray-500">
                            <span class="sr-only">Close</span>
                            <svg class="h-5 w-5" fill="currentColor" viewBox="0 0 20 20">
                                <path fill-rule="evenodd" d="M4.293 4.293a1 1 0 011.414 0L10 8.586l4.293-4.293a1 1 0 111.414 1.414L11.414 10l4.293 4.293a1 1 0 01-1.414 1.414L10 11.414l-4.293 4.293a1 1 0 01-1.414-1.414L8.586 10 4.293 5.707a1 1 0 010-1.414z" clip-rule="evenodd"/>
                            </svg>
                        </button>
                    </div>
                </div>
            </div>
        `;

        // Add close functionality
        toast.querySelector('.toast-close').addEventListener('click', () => {
            PAS.hideToast(toast);
        });

        // Show toast with animation
        toast.style.transform = 'translateX(100%)';
        container.appendChild(toast);
        
        // Trigger animation
        setTimeout(() => {
            toast.style.transform = 'translateX(0)';
        }, 10);

        // Auto-hide after duration
        if (duration > 0) {
            setTimeout(() => {
                PAS.hideToast(toast);
            }, duration);
        }
    };

    PAS.hideToast = function(toast) {
        toast.style.transform = 'translateX(100%)';
        setTimeout(() => {
            if (toast.parentNode) {
                toast.parentNode.removeChild(toast);
            }
        }, 300);
    };

    /**
     * Modal enhancement utilities
     */
    PAS.initModals = function() {
        document.addEventListener('click', function(e) {
            // Close modal when clicking outside
            if (e.target.matches('.modal-backdrop')) {
                PAS.closeModal(e.target.closest('.modal'));
            }

            // Close modal when clicking close button
            if (e.target.matches('.modal-close, .modal-close *')) {
                PAS.closeModal(e.target.closest('.modal'));
            }
        });

        // Close modal with Escape key
        document.addEventListener('keydown', function(e) {
            if (e.key === 'Escape') {
                const modal = document.querySelector('.modal.show');
                if (modal) {
                    PAS.closeModal(modal);
                }
            }
        });
    };

    PAS.openModal = function(modalId) {
        const modal = document.getElementById(modalId);
        if (modal) {
            modal.classList.add('show');
            document.body.classList.add('modal-open');
            
            // Focus management
            const firstInput = modal.querySelector('input, button, textarea, select');
            if (firstInput) {
                firstInput.focus();
            }
        }
    };

    PAS.closeModal = function(modal) {
        if (modal) {
            modal.classList.remove('show');
            document.body.classList.remove('modal-open');
        }
    };

    /**
     * Progress bar animations
     */
    PAS.initProgressBars = function() {
        document.querySelectorAll('.progress-bar').forEach(bar => {
            const percentage = bar.dataset.percentage || 0;
            PAS.animateProgressBar(bar, percentage);
        });
    };

    PAS.animateProgressBar = function(bar, targetPercentage) {
        const fill = bar.querySelector('.progress-fill');
        if (!fill) return;

        let currentPercentage = 0;
        const increment = targetPercentage / 50; // 50 steps for smooth animation
        
        const animate = () => {
            if (currentPercentage < targetPercentage) {
                currentPercentage = Math.min(currentPercentage + increment, targetPercentage);
                fill.style.width = currentPercentage + '%';
                requestAnimationFrame(animate);
            }
        };

        animate();
    };

    /**
     * HTMX event handlers and enhancements
     */
    PAS.initHTMXHandlers = function() {
        // Show loading indicators
        document.body.addEventListener('htmx:beforeRequest', function(e) {
            const button = e.detail.elt;
            if (button.tagName === 'BUTTON') {
                button.disabled = true;
                const originalText = button.textContent;
                button.dataset.originalText = originalText;
                button.innerHTML = `
                    <svg class="animate-spin -ml-1 mr-3 h-5 w-5 text-white inline" xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24">
                        <circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4"></circle>
                        <path class="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
                    </svg>
                    Loading...
                `;
            }
        });

        // Hide loading indicators
        document.body.addEventListener('htmx:afterRequest', function(e) {
            const button = e.detail.elt;
            if (button.tagName === 'BUTTON' && button.dataset.originalText) {
                button.disabled = false;
                button.textContent = button.dataset.originalText;
                delete button.dataset.originalText;
            }
        });

        // Handle HTMX errors
        document.body.addEventListener('htmx:responseError', function(e) {
            PAS.showToast('An error occurred. Please try again.', 'error');
        });

        // Handle successful HTMX responses
        document.body.addEventListener('htmx:afterSwap', function(e) {
            // Reinitialize components in the swapped content
            PAS.initFormValidation();
            PAS.initFileUploads();
        });
    };

    /**
     * Utility functions
     */
    PAS.utils = {
        // Debounce function for search inputs
        debounce: function(func, wait) {
            let timeout;
            return function executedFunction(...args) {
                const later = () => {
                    clearTimeout(timeout);
                    func(...args);
                };
                clearTimeout(timeout);
                timeout = setTimeout(later, wait);
            };
        },

        // Format date for display
        formatDate: function(dateString) {
            const date = new Date(dateString);
            return date.toLocaleDateString('en-US', {
                year: 'numeric',
                month: 'short',
                day: 'numeric'
            });
        },

        // Calculate reading time for abstracts
        calculateReadingTime: function(text) {
            const wordsPerMinute = 200;
            const wordCount = text.split(/\s+/).length;
            const minutes = Math.ceil(wordCount / wordsPerMinute);
            return minutes === 1 ? '1 min read' : `${minutes} min read`;
        },

        // Copy text to clipboard
        copyToClipboard: function(text) {
            if (navigator.clipboard) {
                navigator.clipboard.writeText(text).then(() => {
                    PAS.showToast('Copied to clipboard', 'success');
                });
            } else {
                // Fallback for older browsers
                const textarea = document.createElement('textarea');
                textarea.value = text;
                document.body.appendChild(textarea);
                textarea.select();
                document.execCommand('copy');
                document.body.removeChild(textarea);
                PAS.showToast('Copied to clipboard', 'success');
            }
        }
    };

    // Initialize HTMX handlers
    PAS.initHTMXHandlers();

    // Initialize when DOM is ready
    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', PAS.init);
    } else {
        PAS.init();
    }

})(window.PAS);

// Export for use in other scripts
if (typeof module !== 'undefined' && module.exports) {
    module.exports = window.PAS;
}