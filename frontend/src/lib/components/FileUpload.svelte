<script lang="ts">
  import { createEventDispatcher } from 'svelte';
  import { apiClient } from '../api';
  import LoadingSpinner from './LoadingSpinner.svelte';
  
  export let currentPath = '/';  // Current path for uploads
  
  const dispatch = createEventDispatcher<{
    uploadComplete: { success: boolean; message: string };
    notification: { type: 'success' | 'error' | 'info' | 'warning'; message: string };
  }>();

  let dragActive = false;
  let uploading = false;
  let uploadProgress = new Map<string, { progress: number; status: 'uploading' | 'success' | 'error' }>();
  let fileInput: HTMLInputElement;
  let dragCounter = 0;

  async function handleFileDrop(e: DragEvent) {
    e.preventDefault();
    dragActive = false;
    dragCounter = 0;
    
    const files = e.dataTransfer?.files;
    if (!files || uploading) return;

    await uploadFiles(Array.from(files));
  }

  async function handleFileSelect(e: Event) {
    const input = e.target as HTMLInputElement;
    const files = input.files;
    if (!files || uploading) return;

    await uploadFiles(Array.from(files));
    input.value = ''; // Reset input
  }

  async function uploadFiles(files: File[]) {
    if (files.length === 0) return;

    // Validate files
    const maxSize = 100 * 1024 * 1024; // 100MB
    const invalidFiles = files.filter(file => file.size > maxSize);
    
    if (invalidFiles.length > 0) {
      dispatch('uploadComplete', {
        success: false,
        message: `Files too large: ${invalidFiles.map(f => f.name).join(', ')} (max 100MB each)`
      });
      return;
    }

    uploading = true;
    let successCount = 0;
    let errorCount = 0;
    const errors: string[] = [];

    for (const file of files) {
      try {
        uploadProgress.set(file.name, { progress: 0, status: 'uploading' });
        uploadProgress = uploadProgress; // Trigger reactivity

        // Simulate progress for better UX
        const progressInterval = setInterval(() => {
          const current = uploadProgress.get(file.name);
          if (current && current.progress < 90) {
            uploadProgress.set(file.name, { ...current, progress: current.progress + 10 });
            uploadProgress = uploadProgress;
          }
        }, 100);

        await apiClient.uploadFile(file, currentPath);
        
        clearInterval(progressInterval);
        uploadProgress.set(file.name, { progress: 100, status: 'success' });
        uploadProgress = uploadProgress;
        
        successCount++;
        
        // Remove progress after a delay
        setTimeout(() => {
          uploadProgress.delete(file.name);
          uploadProgress = uploadProgress;
        }, 3000);
        
      } catch (error) {
        console.error(`Upload failed for ${file.name}:`, error);
        uploadProgress.set(file.name, { progress: 0, status: 'error' });
        uploadProgress = uploadProgress;
        errorCount++;
        errors.push(file.name);
        
        // Remove error after a delay
        setTimeout(() => {
          uploadProgress.delete(file.name);
          uploadProgress = uploadProgress;
        }, 5000);
      }
    }

    uploading = false;

    if (successCount > 0) {
      dispatch('uploadComplete', {
        success: true,
        message: `Successfully uploaded ${successCount} file(s)${errorCount > 0 ? `, ${errorCount} failed` : ''}`
      });
    } else {
      dispatch('uploadComplete', {
        success: false,
        message: `Failed to upload: ${errors.join(', ')}`
      });
    }
  }

  function handleDragEnter(e: DragEvent) {
    e.preventDefault();
    dragCounter++;
    if (dragCounter === 1) {
      dragActive = true;
    }
  }

  function handleDragLeave(e: DragEvent) {
    e.preventDefault();
    dragCounter--;
    if (dragCounter === 0) {
      dragActive = false;
    }
  }

  function handleDragOver(e: DragEvent) {
    e.preventDefault();
  }

  function triggerFileInput() {
    if (!uploading) {
      fileInput?.click();
    }
  }

  $: canUpload = !uploading;
  $: hasActiveUploads = uploadProgress.size > 0;
</script>

<div class="w-full space-y-4">
  <!-- Upload Area -->
  <div
    class="relative border-2 border-dashed rounded-lg p-3 sm:p-4 lg:p-6 xl:p-8 text-center transition-all duration-200 group"
    class:border-primary-500={dragActive && canUpload}
    class:bg-primary-50={dragActive && canUpload}
    class:border-gray-300={!dragActive && canUpload}
    class:border-gray-200={!canUpload}
    class:bg-gray-50={!canUpload}
    class:hover:border-primary-400={!dragActive && canUpload}
    class:hover:bg-gray-50={!dragActive && canUpload}
    class:cursor-pointer={canUpload}
    class:cursor-not-allowed={!canUpload}
    on:dragenter={handleDragEnter}
    on:dragleave={handleDragLeave}
    on:dragover={handleDragOver}
    on:drop={handleFileDrop}
    on:click={triggerFileInput}
    on:keydown={(e) => e.key === 'Enter' && canUpload && triggerFileInput()}
    role="button"
    tabindex={canUpload ? 0 : -1}
    aria-label="Upload files"
  >
    <input
      bind:this={fileInput}
      type="file"
      class="hidden"
      multiple
      accept="*/*"
      on:change={handleFileSelect}
      disabled={!canUpload}
    />

    {#if uploading}
      <div class="flex flex-col items-center space-y-4">
        <LoadingSpinner size="lg" />
        <div class="text-center">
          <p class="text-lg font-medium text-gray-700 mb-1">Uploading files...</p>
          <p class="text-sm text-gray-500">Please don't close this page</p>
        </div>
      </div>
    {:else}
      <div class="flex flex-col items-center space-y-4">
        <div class="text-3xl sm:text-4xl lg:text-6xl group-hover:scale-110 transition-transform duration-200">
          {#if dragActive}
            📥
          {:else}
            ☁️
          {/if}
        </div>
        <div class="space-y-2">
          <p class="text-base sm:text-lg lg:text-xl font-medium text-gray-700">
            {#if dragActive}
              Drop files here to upload
            {:else}
              Drag & drop files here
            {/if}
          </p>
          <p class="text-sm text-gray-500">
            or <span class="text-primary-600 font-medium hover:text-primary-700">click to browse</span>
          </p>
          <p class="text-xs text-gray-400 mt-2">
            Maximum file size: 100MB
          </p>
        </div>
      </div>
    {/if}
  </div>

  <!-- Upload Progress -->
  {#if hasActiveUploads}
    <div class="bg-white rounded-lg border shadow-sm p-3 sm:p-4 space-y-3 sm:space-y-4">
      <div class="flex items-center justify-between">
        <h3 class="text-sm font-medium text-gray-700">Upload Progress</h3>
        <span class="text-xs text-gray-500">{uploadProgress.size} file(s)</span>
      </div>
      
      <div class="space-y-3 max-h-48 overflow-y-auto">
        {#each Array.from(uploadProgress.entries()) as [filename, { progress, status }]}
          <div class="bg-gray-50 rounded-lg p-2 sm:p-3 space-y-2">
            <div class="flex items-center justify-between">
              <span class="text-sm font-medium text-gray-700 truncate flex-1 mr-3 break-all" title={filename}>
                {filename}
              </span>
              <div class="flex items-center space-x-2 flex-shrink-0">
                {#if status === 'uploading'}
                  <LoadingSpinner size="sm" />
                  <span class="text-xs text-gray-500 min-w-0">{progress}%</span>
                {:else if status === 'success'}
                  <span class="text-green-600 text-sm">✓</span>
                  <span class="text-xs text-green-600">Complete</span>
                {:else if status === 'error'}
                  <span class="text-red-600 text-sm">✗</span>
                  <span class="text-xs text-red-600">Failed</span>
                {/if}
              </div>
            </div>
            
            <div class="w-full bg-gray-200 rounded-full h-2">
              <div
                class="h-2 rounded-full transition-all duration-300"
                class:bg-primary-500={status === 'uploading'}
                class:bg-green-500={status === 'success'}
                class:bg-red-500={status === 'error'}
                style="width: {status === 'success' ? 100 : status === 'error' ? 0 : progress}%"
              ></div>
            </div>
          </div>
        {/each}
      </div>
    </div>
  {/if}
</div>
