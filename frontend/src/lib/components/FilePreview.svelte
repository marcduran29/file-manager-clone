<script lang="ts">
  import { createEventDispatcher } from 'svelte';
  import type { FileItem, PreviewResponse } from '../types';
  import { apiClient } from '../api';
  import { formatFileSize } from '../utils';
  import LoadingSpinner from './LoadingSpinner.svelte';

  export let file: FileItem | null = null;
  export let show = false;

  const dispatch = createEventDispatcher();

  let previewData: PreviewResponse | null = null;
  let loading = false;
  let error = '';
  let previewContent = '';

  // Load preview when file changes
  $: if (file && show) {
    loadPreview();
  }

  // Load preview data
  async function loadPreview() {
    if (!file) return;

    try {
      loading = true;
      error = '';
      previewContent = '';

      previewData = await apiClient.getFilePreview(file.id);

      // For text files, fetch content directly
      if (previewData && (
          previewData.content_type.startsWith('text/') || 
          previewData.content_type.includes('json') || 
          previewData.content_type.includes('xml'))) {
        
        // Use full API URL for text file content
        const fullUrl = `http://localhost:8000${previewData.preview_url}`;
        const response = await fetch(fullUrl, {
          headers: {
            'Authorization': `Bearer ${localStorage.getItem('access_token')}`
          }
        });
        if (response.ok) {
          previewContent = await response.text();
        }
      }

    } catch (err: any) {
      error = err.message || 'Failed to load preview';
      console.error('Preview error:', err);
    } finally {
      loading = false;
    }
  }

  // Close preview
  function closePreview() {
    show = false;
    file = null;
    previewData = null;
    previewContent = '';
    error = '';
    dispatch('close');
  }

  // Check if content type is an image
  function isImage(contentType: string): boolean {
    return contentType.startsWith('image/');
  }

  // Check if content type is text
  function isText(contentType: string): boolean {
    return contentType.startsWith('text/') || 
           contentType.includes('json') || 
           contentType.includes('xml');
  }

  // Check if content type is PDF
  function isPdf(contentType: string): boolean {
    return contentType.includes('pdf');
  }

  // Download file
  async function downloadFile() {
    if (!file) return;
    
    try {
      // Show feedback that download is starting
      dispatch('download', { file });
    } catch (error) {
      console.error('Failed to trigger download:', error);
    }
  }

  // Handle image load errors
  function handleImageError() {
    error = 'Failed to load image. The image may be corrupted or in an unsupported format.';
  }

  // Handle iframe load errors  
  function handleIframeError() {
    error = 'Failed to load PDF preview. Try downloading the file instead.';
  }
</script>

{#if show && file}
  <div class="fixed inset-0 bg-black bg-opacity-75 flex items-center justify-center z-50 p-2 sm:p-4">
    <div class="bg-white rounded-lg shadow-xl max-w-5xl max-h-[95vh] w-full overflow-hidden flex flex-col">
      <!-- Header -->
      <div class="flex flex-col sm:flex-row items-start sm:items-center justify-between p-3 sm:p-4 border-b border-gray-200 space-y-2 sm:space-y-0">
        <div class="min-w-0 flex-1">
          <h3 class="text-base sm:text-lg font-semibold text-gray-800 break-all">
            {file.name}
          </h3>
          {#if previewData}
            <p class="text-xs sm:text-sm text-gray-500">
              {formatFileSize(previewData.size)} • {previewData.content_type}
            </p>
          {/if}
        </div>
        
        <div class="flex items-center space-x-2 w-full sm:w-auto">
          <button
            on:click={downloadFile}
            class="inline-flex items-center justify-center gap-1.5 px-4 py-2.5 text-sm font-medium text-white bg-gradient-to-r from-green-600 to-green-500 border border-green-600 rounded-lg hover:from-green-700 hover:to-green-600 hover:border-green-700 transition-all duration-200 hover:shadow-lg hover:-translate-y-0.5 flex-1 sm:flex-none"
          >
            <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 10v6m0 0l-3-3m3 3l3-3m2 8H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z"></path>
            </svg>
            Download
          </button>
          <button
            on:click={closePreview}
            class="inline-flex items-center justify-center gap-1.5 px-4 py-2.5 text-sm font-medium text-gray-700 bg-white border border-gray-300 rounded-lg hover:bg-gray-50 hover:border-gray-400 transition-all duration-200 hover:shadow-sm flex-1 sm:flex-none"
          >
            <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12"></path>
            </svg>
            Close
          </button>
        </div>
      </div>

      <!-- Content -->
      <div class="overflow-auto flex-1 max-h-[calc(95vh-6rem)]">
        {#if loading}
          <div class="flex justify-center items-center py-8 sm:py-12">
            <LoadingSpinner />
            <span class="ml-2 text-gray-600 text-sm sm:text-base">Loading preview...</span>
          </div>
        {:else if error}
          <div class="p-3 sm:p-6">
            <div class="bg-red-50 border border-red-200 text-red-700 px-3 sm:px-4 py-3 rounded-lg">
              <div class="flex items-start sm:items-center">
                <svg class="w-5 h-5 text-red-500 mr-2 mt-0.5 sm:mt-0 flex-shrink-0" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-2.5L13.732 4c-.77-.833-1.732-.833-2.464 0L4.35 16.5c-.77.833.192 2.5 1.732 2.5z"></path>
                </svg>
                <div>
                  <strong>Preview not available</strong>
                  <p class="text-sm mt-1">{error}</p>
                </div>
              </div>
            </div>
            
            <div class="mt-4 text-center">
              <p class="text-gray-600 mb-4 text-sm sm:text-base">Preview is not supported for this file type.</p>
              <button
                on:click={downloadFile}
                class="inline-flex items-center gap-1.5 px-4 py-2.5 text-sm font-medium text-white bg-gradient-to-r from-blue-600 to-blue-500 border border-blue-600 rounded-lg hover:from-blue-700 hover:to-blue-600 hover:border-blue-700 transition-all duration-200 hover:shadow-lg hover:-translate-y-0.5"
              >
                <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 10v6m0 0l-3-3m3 3l3-3m2 8H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z"></path>
                </svg>
                Download File
              </button>
            </div>
          </div>
        {:else if previewData}
          <div class="p-3 sm:p-6">
            {#if isImage(previewData.content_type)}
              <!-- Image Preview -->
              <div class="text-center">
                <img 
                  src={`http://localhost:8000${previewData.preview_url}`}
                  alt={file.name}
                  class="max-w-full max-h-80 sm:max-h-96 object-contain mx-auto rounded shadow"
                  on:error={handleImageError}
                />
              </div>
              
            {:else if isText(previewData.content_type)}
              <!-- Text Preview -->
              <div class="text-sm sm:text-base">
                <div class="mb-2 text-gray-600">
                  <strong>File Content:</strong>
                </div>
                <pre class="bg-gray-50 p-3 sm:p-4 rounded border overflow-auto max-h-80 sm:max-h-96 text-xs sm:text-sm font-mono whitespace-pre-wrap">{previewContent}</pre>
              </div>
              
            {:else if isPdf(previewData.content_type)}
              <!-- PDF Preview -->
              <div class="text-center">
                <iframe
                  src={previewData.preview_url}
                  title="PDF Preview"
                  class="w-full h-80 sm:h-96 border rounded"
                  on:error={handleIframeError}
                ></iframe>
                <p class="text-xs sm:text-sm text-gray-600 mt-2">
                  If the PDF doesn't load, <a href={previewData.preview_url} target="_blank" class="text-blue-600 hover:underline">open in new tab</a>
                </p>
              </div>
              
            {:else}
              <!-- Unsupported Type -->
              <div class="text-center py-6 sm:py-8">
                <div class="w-16 h-16 mx-auto mb-4 bg-gray-100 rounded-full flex items-center justify-center">
                  <svg class="w-8 h-8 text-gray-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z"></path>
                  </svg>
                </div>
                <p class="mt-2 text-gray-600 text-sm sm:text-base font-medium">Preview not available for this file type</p>
                <p class="text-xs sm:text-sm text-gray-500 mt-1">{previewData.content_type}</p>
                <button
                  on:click={downloadFile}
                  class="inline-flex items-center gap-1.5 mt-4 px-4 py-2.5 text-sm font-medium text-white bg-gradient-to-r from-blue-600 to-blue-500 border border-blue-600 rounded-lg hover:from-blue-700 hover:to-blue-600 hover:border-blue-700 transition-all duration-200 hover:shadow-lg hover:-translate-y-0.5"
                >
                  <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 10v6m0 0l-3-3m3 3l3-3m2 8H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z"></path>
                  </svg>
                  Download File
                </button>
              </div>
            {/if}
          </div>
        {/if}
      </div>
    </div>
  </div>
{/if}

<style>
  /* Ensure proper z-index for modal */
  :global(body.modal-open) {
    overflow: hidden;
  }
</style>
