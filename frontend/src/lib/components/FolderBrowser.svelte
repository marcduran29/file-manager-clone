<script lang="ts">
  import { createEventDispatcher, onMount } from 'svelte';
  import type { BrowseResponse, FolderCreate } from '../types';
  import { apiClient } from '../api';
  import { formatFileSize, formatDate, formatFileSizeForDashboard } from '../utils';
  import LoadingSpinner from './LoadingSpinner.svelte';
  import ConfirmDialog from './ConfirmDialog.svelte';
  import Notification from './Notification.svelte';

  export let currentPath = '/';
  export let downloadingFiles: Set<string> = new Set();
  export let refreshing = false;

  const dispatch = createEventDispatcher();

  let browseData: BrowseResponse | null = null;
  let loading = false;
  let error = '';
  let showCreateFolder = false;
  let newFolderName = '';
  let showDeleteConfirm = false;
  let folderToDelete: any = null;
  let showFolderEditConfirm = false;
  let folderToEdit: any = null;
  let newEditFolderName = '';
  let showFileDeleteConfirm = false;
  let fileToDelete: any = null;
  let showFileEditConfirm = false;
  let fileToEdit: any = null;
  let newFileName = '';
  let notification = '';
  let processingFiles = new Set<string>();

  let isLoading = false;
  
  // Drag & Drop state
  let draggedFile: any = null;
  let dragOverFolder: any = null;

  async function loadBrowseData() {
    // Prevent multiple simultaneous requests
    if (isLoading) {
      console.log('FolderBrowser: Already loading, skipping request');
      return;
    }

    try {
      isLoading = true;
      loading = true;
      error = '';
      console.log('FolderBrowser: Loading browse data for path:', currentPath);
      
      // Add timeout to prevent hanging
      const timeoutPromise = new Promise((_, reject) => 
        setTimeout(() => reject(new Error('Request timeout')), 10000)
      );
      
      const dataPromise = apiClient.browse(currentPath);
      const data = await Promise.race([dataPromise, timeoutPromise]) as any;
      
      browseData = data;
      
      console.log('FolderBrowser: Browse data loaded successfully:', data);
      console.log('FolderBrowser: Files count:', data?.files?.length || 0);
      console.log('FolderBrowser: Folders count:', data?.folders?.length || 0);
    } catch (err: any) {
      error = err.message || 'Failed to load folder contents';
      console.error('FolderBrowser: Browse error:', err);
      browseData = null;
    } finally {
      loading = false;
      isLoading = false;
      console.log('FolderBrowser: Loading finished, loading =', loading);
    }
  }

  // Expose refresh function for parent component
  export function refresh() {
    console.log('FolderBrowser: External refresh called');
    return loadBrowseData();
  }

  // Force a complete refresh by clearing data first
  export function forceRefresh() {
    console.log('FolderBrowser: Force refresh called');
    browseData = null;
    isLoading = false; // Reset loading guard
    loading = false;   // Reset loading state
    error = '';        // Clear any errors
    return loadBrowseData();
  }

  // Navigate to folder
  function navigateToFolder(folderPath: string) {
    currentPath = folderPath;
    dispatch('pathChanged', { path: currentPath });
    loadBrowseData();
  }

  // Navigate up (parent folder)
  function navigateUp() {
    if (currentPath === '/') return;
    
    const pathParts = currentPath.split('/').filter(p => p);
    pathParts.pop(); // Remove last part
    
    const newPath = pathParts.length > 0 ? '/' + pathParts.join('/') : '/';
    navigateToFolder(newPath);
  }

  // Create new folder
  async function createFolder() {
    if (!newFolderName.trim()) return;

    try {
      const folderData: FolderCreate = {
        name: newFolderName.trim(),
        path: currentPath
      };

      await apiClient.createFolder(folderData);
      
      newFolderName = '';
      showCreateFolder = false;
      notification = 'Folder created successfully!';
      
      // Reload browse data
      await loadBrowseData();
      
    } catch (err: any) {
      error = err.message || 'Failed to create folder';
      console.error('Create folder error:', err);
    }
  }

  // Delete folder
  async function deleteFolder(folder: any) {
    try {
      await apiClient.deleteFolder(folder.id);
      
      showDeleteConfirm = false;
      folderToDelete = null;
      notification = 'Folder deleted successfully!';
      
      // Reload browse data
      await loadBrowseData();
      
    } catch (err: any) {
      error = err.message || 'Failed to delete folder';
      console.error('Delete folder error:', err);
    }
  }

  // Edit folder
  async function editFolder(folder: any, newName: string) {
    try {
      await apiClient.updateFolder(folder.id, { name: newName });
      
      showFolderEditConfirm = false;
      folderToEdit = null;
      newEditFolderName = '';
      notification = 'Folder renamed successfully!';
      
      // Reload browse data
      await loadBrowseData();
      
    } catch (err: any) {
      error = err.message || 'Failed to rename folder';
      console.error('Edit folder error:', err);
    }
  }

  // Handle file selection
  function selectFile(file: any) {
    dispatch('fileSelected', { file });
  }

  // Delete file
  async function deleteFile() {
    if (!fileToDelete) return;

    try {
      processingFiles.add(fileToDelete.id);
      processingFiles = processingFiles;

      await apiClient.deleteFile(fileToDelete.id);
      
      showFileDeleteConfirm = false;
      fileToDelete = null;
      notification = 'File deleted successfully!';
      
      // Dispatch event to parent for notifications
      dispatch('fileDeleted', { 
        success: true, 
        message: 'File deleted successfully',
        fileId: fileToDelete?.id 
      });
      
      // Reload browse data
      await loadBrowseData();
      
    } catch (err: any) {
      error = err.message || 'Failed to delete file';
      console.error('Delete file error:', err);
      
      dispatch('fileDeleted', { 
        success: false, 
        message: err.message || 'Failed to delete file',
        fileId: fileToDelete?.id 
      });
    } finally {
      if (fileToDelete) {
        processingFiles.delete(fileToDelete.id);
        processingFiles = processingFiles;
      }
      showFileDeleteConfirm = false;
      fileToDelete = null;
    }
  }

  // Edit file name
  async function editFileName() {
    if (!fileToEdit || !newFileName.trim()) {
      console.log('editFileName: Missing fileToEdit or newFileName');
      return;
    }

    const currentFileId = fileToEdit.id; // Store the ID before clearing
    console.log('editFileName: Starting rename for file:', fileToEdit.name, 'to:', newFileName.trim());

    try {
      processingFiles.add(currentFileId);
      processingFiles = processingFiles;
      console.log('editFileName: Added to processing files:', currentFileId);

      const result = await apiClient.renameFile(currentFileId, newFileName.trim());
      console.log('editFileName: Rename API call successful:', result);
      
      notification = 'File renamed successfully!';
      
      // Dispatch event to parent for notifications
      dispatch('notification', { 
        type: 'success', 
        message: 'File renamed successfully' 
      });
      
      // Reload browse data
      console.log('editFileName: Reloading browse data...');
      await loadBrowseData();
      console.log('editFileName: Browse data reloaded');
      
    } catch (err: any) {
      error = err.message || 'Failed to rename file';
      console.error('Rename file error:', err);
      
      dispatch('notification', { 
        type: 'error', 
        message: err.message || 'Failed to rename file' 
      });
    } finally {
      // Always clean up processing state
      console.log('editFileName: Cleaning up processing state for:', currentFileId);
      processingFiles.delete(currentFileId);
      processingFiles = processingFiles;
      
      // Reset modal state
      showFileEditConfirm = false;
      fileToEdit = null;
      newFileName = '';
      console.log('editFileName: Cleanup complete');
    }
  }

  // Load initial data
  onMount(() => {
    console.log('FolderBrowser: Component mounted, loading initial data...');
    console.log('FolderBrowser: Initial currentPath =', currentPath);
    loadBrowseData();
  });

  // Drag & Drop functions
  function handleDragStart(event: DragEvent, file: any) {
    console.log('Drag started for file:', file.name);
    draggedFile = file;
    if (event.dataTransfer) {
      event.dataTransfer.effectAllowed = 'move';
      event.dataTransfer.setData('text/plain', file.id);
    }
  }

  function handleDragOver(event: DragEvent, folder: any) {
    event.preventDefault();
    if (event.dataTransfer) {
      event.dataTransfer.dropEffect = 'move';
    }
    dragOverFolder = folder;
  }

  function handleDragLeave(event: DragEvent) {
    // Only clear if we're actually leaving the folder element
    const rect = (event.currentTarget as HTMLElement).getBoundingClientRect();
    const x = event.clientX;
    const y = event.clientY;
    
    if (x < rect.left || x > rect.right || y < rect.top || y > rect.bottom) {
      dragOverFolder = null;
    }
  }

  async function handleDrop(event: DragEvent, targetFolder: any) {
    event.preventDefault();
    dragOverFolder = null;
    
    if (!draggedFile) {
      console.log('No file being dragged');
      return;
    }

    if (draggedFile.path === targetFolder.full_path) {
      console.log('File is already in target folder');
      notification = `File is already in folder "${targetFolder.name}"`;
      draggedFile = null;
      return;
    }

    try {
      console.log(`Moving file "${draggedFile.name}" to folder "${targetFolder.name}"`);
      
      // Add file to processing state
      processingFiles.add(draggedFile.id);
      processingFiles = processingFiles;

      // Call API to move file
      await apiClient.moveFile(draggedFile.id, targetFolder.full_path);
      
      notification = `Moved "${draggedFile.name}" to "${targetFolder.name}" successfully!`;
      
      // Reload browse data to reflect changes
      await loadBrowseData();
      
    } catch (err: any) {
      console.error('Move file error:', err);
      error = err.message || 'Failed to move file';
      notification = `Failed to move "${draggedFile.name}": ${err.message || 'Unknown error'}`;
    } finally {
      // Remove from processing state
      processingFiles.delete(draggedFile.id);
      processingFiles = processingFiles;
      draggedFile = null;
    }
  }

  // Handle drop on navigation area (to move files to parent or root)
  async function handleDropOnNavigation(event: DragEvent) {
    event.preventDefault();
    
    if (!draggedFile) {
      console.log('No file being dragged');
      return;
    }

    // Determine target path (parent folder)
    let targetPath = '/';
    if (currentPath !== '/') {
      const pathParts = currentPath.split('/').filter(p => p);
      pathParts.pop(); // Remove last part (current folder)
      targetPath = pathParts.length > 0 ? '/' + pathParts.join('/') : '/';
    }

    if (draggedFile.path === targetPath) {
      console.log('File is already in target location');
      notification = `File is already in the target location`;
      draggedFile = null;
      return;
    }

    try {
      console.log(`Moving file "${draggedFile.name}" to path "${targetPath}"`);
      
      // Add file to processing state
      processingFiles.add(draggedFile.id);
      processingFiles = processingFiles;

      // Call API to move file
      await apiClient.moveFile(draggedFile.id, targetPath);
      
      const targetName = targetPath === '/' ? 'root folder' : 'parent folder';
      notification = `Moved "${draggedFile.name}" to ${targetName} successfully!`;
      
      // Reload browse data to reflect changes
      await loadBrowseData();
      
    } catch (err: any) {
      console.error('Move file error:', err);
      error = err.message || 'Failed to move file';
      notification = `Failed to move "${draggedFile.name}": ${err.message || 'Unknown error'}`;
    } finally {
      // Remove from processing state
      processingFiles.delete(draggedFile.id);
      processingFiles = processingFiles;
      draggedFile = null;
    }
  }
</script>

<div class="folder-browser">
  <!-- Navigation Bar -->
  <div 
    class="flex flex-col sm:flex-row items-start sm:items-center justify-between mb-4 p-3 bg-gray-50 rounded-lg space-y-2 sm:space-y-0 transition-all duration-200 {draggedFile ? 'border-2 border-dashed border-blue-400 bg-blue-50' : ''}"
    on:dragover={(e) => {
      if (draggedFile) {
        e.preventDefault();
        e.dataTransfer.dropEffect = 'move';
      }
    }}
    on:drop={handleDropOnNavigation}
  >
    <div class="flex flex-col sm:flex-row items-start sm:items-center space-y-2 sm:space-y-0 sm:space-x-2 w-full sm:w-auto">
      <button
        on:click={navigateUp}
        disabled={currentPath === '/'}
        class="px-3 py-1 text-sm bg-blue-500 text-white rounded hover:bg-blue-600 disabled:opacity-50 disabled:cursor-not-allowed"
      >
        ← Back
      </button>
      
      <div class="flex flex-col sm:flex-row items-start sm:items-center space-y-1 sm:space-y-0 sm:space-x-2">
        <span class="text-gray-600 text-sm">Path:</span>
        <code class="bg-white px-2 py-1 rounded text-xs sm:text-sm border break-all">{currentPath}</code>
      </div>
      
      {#if draggedFile}
        <div class="text-xs text-blue-600 font-medium bg-blue-100 px-2 py-1 rounded">
          📤 Drop here to move to {currentPath === '/' ? 'root' : 'parent folder'}
        </div>
      {/if}
    </div>

    <button
      on:click={() => showCreateFolder = true}
      class="inline-flex items-center gap-1.5 px-4 py-2 text-sm font-medium text-white bg-gradient-to-r from-green-600 to-green-500 border border-green-600 rounded-lg hover:from-green-700 hover:to-green-600 hover:border-green-700 transition-all duration-200 hover:shadow-lg hover:-translate-y-0.5 w-full sm:w-auto"
    >
      <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
        <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 6v6m0 0v6m0-6h6m-6 0H6"></path>
      </svg>
      New Folder
    </button>
  </div>

  <!-- Loading State -->
  {#if loading || refreshing}
    <div class="flex justify-center items-center py-8">
      <LoadingSpinner />
      <span class="ml-2 text-gray-600">
        {loading ? 'Loading folder contents...' : 'Refreshing...'}
      </span>
    </div>
  {:else if error}
    <div class="bg-red-50 border border-red-200 text-red-700 px-4 py-3 rounded mb-4">
      {error}
    </div>
  {:else if browseData}
    <!-- Folder Contents -->
    <div class="space-y-2">
      <!-- Folders -->
      {#each browseData.folders as folder}
        <div 
          class="flex flex-col sm:flex-row items-start sm:items-center justify-between p-3 border border-blue-200 rounded hover:bg-blue-100 space-y-2 sm:space-y-0 transition-colors {dragOverFolder === folder ? 'bg-blue-200 border-blue-400 border-2' : 'bg-blue-50'}"
          on:dragover={(e) => handleDragOver(e, folder)}
          on:dragleave={handleDragLeave}
          on:drop={(e) => handleDrop(e, folder)}
        >
          <div class="flex items-start sm:items-center space-x-3 w-full sm:w-auto">
            <button
              on:click={() => navigateToFolder(folder.full_path)}
              class="text-blue-600 hover:text-blue-800 text-xl mt-1 sm:mt-0 transition-colors duration-200 hover:scale-110"
              title="Click to open folder"
            >
              📁
            </button>
            <div class="min-w-0 flex-1">
              <button
                on:click={() => navigateToFolder(folder.full_path)}
                class="text-blue-700 hover:text-blue-900 font-medium text-left break-all"
              >
                {folder.name}
              </button>
              <p class="text-sm text-gray-500">Created: {formatDate(folder.created_date)}</p>
            </div>
          </div>
          
          <div class="flex items-center gap-2">
            <button
              on:click={() => { 
                folderToEdit = folder; 
                newEditFolderName = folder.name; 
                showFolderEditConfirm = true; 
              }}
              class="inline-flex items-center gap-1.5 px-3 py-1.5 text-sm font-medium text-orange-700 bg-orange-50 border border-orange-200 rounded-lg hover:bg-orange-100 hover:border-orange-300 transition-all duration-200 hover:shadow-sm"
              title="Edit folder name"
            >
              <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M11 5H6a2 2 0 00-2 2v11a2 2 0 002 2h11a2 2 0 002-2v-5m-1.414-9.414a2 2 0 112.828 2.828L11.828 15H9v-2.828l8.586-8.586z"></path>
              </svg>
              Edit
            </button>
            
            <button
              on:click={() => { folderToDelete = folder; showDeleteConfirm = true; }}
              class="inline-flex items-center gap-1.5 px-3 py-1.5 text-sm font-medium text-red-700 bg-red-50 border border-red-200 rounded-lg hover:bg-red-100 hover:border-red-300 transition-all duration-200 hover:shadow-sm"
              title="Delete folder"
            >
              <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16"></path>
              </svg>
              Delete
            </button>
          </div>
        </div>
      {/each}

      <!-- Files -->
      {#each browseData.files as file}
        <div 
          class="flex flex-col sm:flex-row items-start sm:items-center justify-between p-3 bg-white border border-gray-200 rounded hover:bg-gray-50 space-y-2 sm:space-y-0 cursor-move {processingFiles.has(file.id) ? 'opacity-50' : ''}"
          draggable="true"
          on:dragstart={(e) => handleDragStart(e, file)}
        >
          <div class="flex items-start sm:items-center space-x-3 w-full sm:w-auto min-w-0">
            <span class="text-gray-600 text-xl mt-1 sm:mt-0">📄</span>
            <div class="min-w-0 flex-1">
              <button
                on:click={() => selectFile(file)}
                class="text-gray-800 hover:text-blue-600 font-medium text-left break-all"
              >
                {file.name}
              </button>
              <p class="text-sm text-gray-500 break-all">
                {formatFileSize(file.size)} • {file.content_type} • {formatDate(file.upload_date)}
              </p>
            </div>
          </div>
          
          <div class="flex flex-wrap gap-2 w-full sm:w-auto justify-start sm:justify-end">
            {#if processingFiles.has(file.id)}
              <span class="inline-flex items-center gap-1 text-gray-500 text-sm px-3 py-1.5 bg-gray-100 rounded-lg">
                <div class="w-3 h-3 border-2 border-gray-400 border-t-transparent rounded-full animate-spin"></div>
                Processing...
              </span>
            {:else}
              <button
                on:click={() => {
                  console.log('Preview button clicked for file:', file);
                  dispatch('fileAction', { action: 'preview', file });
                }}
                class="inline-flex items-center gap-1.5 px-3 py-1.5 text-sm font-medium text-blue-700 bg-blue-50 border border-blue-200 rounded-lg hover:bg-blue-100 hover:border-blue-300 transition-all duration-200 hover:shadow-sm"
                title="Preview file"
              >
                <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M15 12a3 3 0 11-6 0 3 3 0 016 0z"></path>
                  <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M2.458 12C3.732 7.943 7.523 5 12 5c4.478 0 8.268 2.943 9.542 7-1.274 4.057-5.064 7-9.542 7-4.477 0-8.268-2.943-9.542-7z"></path>
                </svg>
                Preview
              </button>
              <button
                on:click={() => {
                  console.log('Download button clicked for file:', file);
                  dispatch('fileAction', { action: 'download', file });
                }}
                class="inline-flex items-center gap-1.5 px-3 py-1.5 text-sm font-medium text-green-700 bg-green-50 border border-green-200 rounded-lg hover:bg-green-100 hover:border-green-300 transition-all duration-200 hover:shadow-sm disabled:opacity-50 disabled:cursor-not-allowed disabled:hover:bg-green-50"
                disabled={downloadingFiles.has(file.id)}
                title={downloadingFiles.has(file.id) ? "Downloading..." : "Download file"}
              >
                {#if downloadingFiles.has(file.id)}
                  <div class="w-4 h-4 border-2 border-green-600 border-t-transparent rounded-full animate-spin"></div>
                  Downloading...
                {:else}
                  <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 10v6m0 0l-3-3m3 3l3-3m2 8H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z"></path>
                  </svg>
                  Download
                {/if}
              </button>
              <button
                on:click={() => { 
                  fileToEdit = file; 
                  newFileName = file.name;
                  showFileEditConfirm = true; 
                }}
                class="inline-flex items-center gap-1.5 px-3 py-1.5 text-sm font-medium text-orange-700 bg-orange-50 border border-orange-200 rounded-lg hover:bg-orange-100 hover:border-orange-300 transition-all duration-200 hover:shadow-sm"
                title="Edit file name"
              >
                <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M11 5H6a2 2 0 00-2 2v11a2 2 0 002 2h11a2 2 0 002-2v-5m-1.414-9.414a2 2 0 112.828 2.828L11.828 15H9v-2.828l8.586-8.586z"></path>
                </svg>
                Edit
              </button>
              <button
                on:click={() => { fileToDelete = file; showFileDeleteConfirm = true; }}
                class="inline-flex items-center gap-1.5 px-3 py-1.5 text-sm font-medium text-red-700 bg-red-50 border border-red-200 rounded-lg hover:bg-red-100 hover:border-red-300 transition-all duration-200 hover:shadow-sm"
                title="Delete file"
              >
                <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16"></path>
                </svg>
                Delete
              </button>
            {/if}
          </div>
        </div>
      {/each}

      <!-- Empty State -->
      {#if browseData.folders.length === 0 && browseData.files.length === 0}
        <div class="text-center py-8 text-gray-500">
          <span class="text-4xl">📁</span>
          <p class="mt-2">This folder is empty</p>
          <p class="text-sm">Upload files or create subfolders to get started</p>
        </div>
      {/if}
    </div>
  {/if}
</div>

<!-- Create Folder Dialog -->
{#if showCreateFolder}
  <div class="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50 p-4">
    <div class="bg-white p-4 sm:p-6 rounded-lg shadow-lg max-w-md w-full">
      <h3 class="text-base sm:text-lg font-semibold mb-3 sm:mb-4">Create New Folder</h3>
      
      <div class="mb-3 sm:mb-4">
        <label for="folderName" class="block text-sm font-medium text-gray-700 mb-2">
          Folder Name
        </label>
        <input
          id="folderName"
          type="text"
          bind:value={newFolderName}
          placeholder="Enter folder name"
          class="w-full px-3 py-2 border border-gray-300 rounded focus:outline-none focus:ring-2 focus:ring-blue-500 text-sm sm:text-base"
          on:keydown={(e) => e.key === 'Enter' && createFolder()}
        />
      </div>
      
      <div class="flex flex-col sm:flex-row justify-end space-y-2 sm:space-y-0 sm:space-x-3">
        <button
          on:click={() => { showCreateFolder = false; newFolderName = ''; }}
          class="inline-flex items-center justify-center gap-1.5 px-4 py-2.5 text-sm font-medium text-gray-700 bg-white border border-gray-300 rounded-lg hover:bg-gray-50 hover:border-gray-400 transition-all duration-200 hover:shadow-sm w-full sm:w-auto"
        >
          <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12"></path>
          </svg>
          Cancel
        </button>
        <button
          on:click={createFolder}
          disabled={!newFolderName.trim()}
          class="inline-flex items-center justify-center gap-1.5 px-4 py-2.5 text-sm font-medium text-white bg-gradient-to-r from-blue-600 to-blue-500 border border-blue-600 rounded-lg hover:from-blue-700 hover:to-blue-600 hover:border-blue-700 disabled:opacity-50 disabled:cursor-not-allowed disabled:hover:from-blue-600 disabled:hover:to-blue-500 transition-all duration-200 hover:shadow-lg hover:-translate-y-0.5 w-full sm:w-auto"
        >
          <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 6v6m0 0v6m0-6h6m-6 0H6"></path>
          </svg>
          Create Folder
        </button>
      </div>
    </div>
  </div>
{/if}

<!-- Delete Confirmation Dialog -->
{#if showDeleteConfirm && folderToDelete}
  <ConfirmDialog
    title="Delete Folder"
    message="Are you sure you want to delete the folder '{folderToDelete.name}'? This action cannot be undone and the folder must be empty."
    confirmText="Delete"
    on:confirm={() => deleteFolder(folderToDelete)}
    on:cancel={() => { showDeleteConfirm = false; folderToDelete = null; }}
  />
{/if}

<!-- Edit Folder Dialog -->
{#if showFolderEditConfirm && folderToEdit}
  <div class="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50 p-4">
    <div class="bg-white rounded-xl shadow-2xl max-w-md w-full border border-gray-200">
      <div class="p-6">
        <h3 class="text-lg font-semibold text-gray-800 mb-4">Edit Folder Name</h3>
        <div class="mb-4">
          <label class="block text-sm font-medium text-gray-700 mb-2">New folder name:</label>
          <input
            bind:value={newEditFolderName}
            type="text"
            class="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
            placeholder="Enter new folder name"
            on:keydown={(e) => {
              if (e.key === 'Enter' && newEditFolderName.trim()) {
                editFolder(folderToEdit, newEditFolderName.trim());
              }
            }}
          />
        </div>
        <div class="flex gap-3 justify-end">
          <button
            on:click={() => { 
              showFolderEditConfirm = false; 
              folderToEdit = null; 
              newEditFolderName = ''; 
            }}
            class="px-4 py-2 text-gray-700 bg-gray-100 rounded-lg hover:bg-gray-200 transition-colors"
          >
            Cancel
          </button>
          <button
            on:click={() => editFolder(folderToEdit, newEditFolderName.trim())}
            disabled={!newEditFolderName.trim()}
            class="px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
          >
            Save
          </button>
        </div>
      </div>
    </div>
  </div>
{/if}

<!-- File Delete Confirmation Dialog -->
{#if showFileDeleteConfirm && fileToDelete}
  <ConfirmDialog
    bind:show={showFileDeleteConfirm}
    title="Delete File"
    message="Are you sure you want to delete '{fileToDelete.name}'? This action cannot be undone."
    confirmText="Delete"
    cancelText="Cancel"
    type="danger"
    loading={processingFiles.has(fileToDelete.id)}
    on:confirm={deleteFile}
    on:cancel={() => {
      showFileDeleteConfirm = false;
      fileToDelete = null;
    }}
  />
{/if}

<!-- File Edit/Rename Dialog -->
{#if showFileEditConfirm && fileToEdit}
  <div class="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50 p-4">
    <div class="bg-white p-4 sm:p-6 rounded-lg shadow-lg max-w-md w-full">
      <h3 class="text-base sm:text-lg font-semibold mb-3 sm:mb-4">Rename File</h3>
      
      <div class="mb-3 sm:mb-4">
        <label for="fileName" class="block text-sm font-medium text-gray-700 mb-2">
          New File Name
        </label>
        <input
          id="fileName"
          type="text"
          bind:value={newFileName}
          placeholder="Enter new file name"
          class="w-full px-3 py-2 border border-gray-300 rounded-md shadow-sm focus:outline-none focus:ring-blue-500 focus:border-blue-500"
          disabled={processingFiles.has(fileToEdit.id)}
        />
      </div>
      
      <div class="flex flex-col sm:flex-row gap-2 sm:gap-3">
        <button
          on:click={() => {
            showFileEditConfirm = false;
            fileToEdit = null;
            newFileName = '';
          }}
          class="w-full sm:w-auto px-4 py-2 text-sm font-medium text-gray-700 bg-white border border-gray-300 rounded-md hover:bg-gray-50 focus:outline-none focus:ring-2 focus:ring-blue-500 focus:ring-offset-2"
          disabled={processingFiles.has(fileToEdit?.id)}
        >
          Cancel
        </button>
        <button
          on:click={editFileName}
          class="w-full sm:w-auto px-4 py-2 text-sm font-medium text-white bg-orange-600 border border-transparent rounded-md hover:bg-orange-700 focus:outline-none focus:ring-2 focus:ring-orange-500 focus:ring-offset-2 disabled:opacity-50 disabled:cursor-not-allowed"
          disabled={!newFileName.trim() || processingFiles.has(fileToEdit?.id)}
        >
          {#if processingFiles.has(fileToEdit?.id)}
            <div class="flex items-center gap-2">
              <div class="w-4 h-4 border-2 border-white border-t-transparent rounded-full animate-spin"></div>
              Renaming...
            </div>
          {:else}
            Rename
          {/if}
        </button>
      </div>
    </div>
  </div>
{/if}

<!-- Notification -->
{#if notification}
  <Notification
    message={notification}
    type="success"
    on:close={() => notification = ''}
  />
{/if}

<style>
  .folder-browser {
    background-color: white;
    border: 1px solid #e5e7eb;
    border-radius: 0.5rem;
    padding: 1rem;
  }

  /* Drag & Drop styles */
  [draggable="true"] {
    user-select: none;
    transition: all 0.2s ease;
  }

  [draggable="true"]:hover {
    transform: translateY(-2px);
    box-shadow: 0 8px 25px rgba(0, 0, 0, 0.15);
    border-color: #3b82f6;
  }

  /* Drop zone highlighting */
  .drop-zone-active {
    background-color: #dbeafe !important;
    border-color: #3b82f6 !important;
    border-width: 2px !important;
    transform: scale(1.02);
    transition: all 0.2s ease;
    box-shadow: 0 4px 12px rgba(59, 130, 246, 0.15);
  }

  /* Enhanced button animations */
  button:not(:disabled):hover {
    transform: translateY(-1px);
  }

  button:not(:disabled):active {
    transform: translateY(0);
  }

  /* Loading animation */
  @keyframes spin {
    to {
      transform: rotate(360deg);
    }
  }

  .animate-spin {
    animation: spin 1s linear infinite;
  }

  /* Navigation drop zone styling */
  .navigation-drop-zone {
    position: relative;
    overflow: hidden;
  }

  .navigation-drop-zone::before {
    content: '';
    position: absolute;
    top: 0;
    left: 0;
    right: 0;
    bottom: 0;
    background: linear-gradient(45deg, transparent 40%, rgba(59, 130, 246, 0.1) 50%, transparent 60%);
    opacity: 0;
    transition: opacity 0.3s ease;
  }

  .navigation-drop-zone.drag-over::before {
    opacity: 1;
  }
</style>
