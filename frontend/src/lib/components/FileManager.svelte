<script lang="ts">
	import { onMount, createEventDispatcher } from 'svelte';
	import { apiClient } from '$lib/api';
	import type { FileItem } from '$lib/types';
	import FileUpload from '$lib/components/FileUpload.svelte';
	import FolderBrowser from '$lib/components/FolderBrowser.svelte';
	import FilePreview from '$lib/components/FilePreview.svelte';
	import Notification from '$lib/components/Notification.svelte';

	const dispatch = createEventDispatcher();

	let loading = true;
	let currentPath = '/';
	let storageStats: any = null;
	let folderBrowser: any;

	let previewFile: FileItem | null = null;
	let showPreview = false;
	let downloadingFiles = new Set<string>();
	let refreshing = false;

	let notifications: Array<{
		id: string;
		type: 'success' | 'error' | 'info' | 'warning';
		message: string;
	}> = [];

	onMount(async () => {
		await loadStorageStats();
		loading = false;
	});

	async function loadStorageStats() {
		try {
			storageStats = await apiClient.getStorageStats();
		} catch (error) {
			console.error('Failed to load storage stats:', error);
			showNotification('error', 'Failed to load storage statistics');
		}
	}

	function handlePathChanged(event: CustomEvent) {
		currentPath = event.detail.path;
	}

	function handleFileDeleted(event: CustomEvent) {
		const { success, message } = event.detail;
		showNotification(success ? 'success' : 'error', message);
		if (success) {
			loadStorageStats();
		}
	}

	async function handleFileAction(event: CustomEvent) {
		const { action, file } = event.detail;
		console.log('FileManager: Received fileAction event:', { action, file });
		console.log('FileManager: File properties:', Object.keys(file));
		
		switch (action) {
			case 'preview':
				// Remove the type check for now to see if it works
				console.log('FileManager: Opening preview for file:', file);
				previewFile = file;
				showPreview = true;
				showNotification('info', `Opening preview for ${file.name}`);
				break;
			case 'download':
				console.log('FileManager: Starting download for file:', file);
				await handleDownload(file);
				break;
			case 'delete':
				console.log('FileManager: Starting delete for file:', file);
				await handleDelete(file);
				break;
			default:
				console.log('FileManager: Unknown action:', action);
		}
	}

	async function handleDownload(file: FileItem) {
		console.log('FileManager: handleDownload called with file:', file);
		
		if (downloadingFiles.has(file.id)) {
			showNotification('warning', 'Download already in progress');
			return;
		}

		try {
			downloadingFiles.add(file.id);
			downloadingFiles = downloadingFiles; // Trigger reactivity
			
			showNotification('info', `Starting download of ${file.name}...`);
			
			console.log('FileManager: Calling apiClient.downloadFile for file ID:', file.id);
			const response = await apiClient.downloadFile(file.id);
			
			// Check if the response is successful
			if (!response.ok) {
				throw new Error(`Download failed: ${response.status} ${response.statusText}`);
			}
			
			const blob = await response.blob();
			const url = window.URL.createObjectURL(blob);
			const a = document.createElement('a');
			a.href = url;
			a.download = file.name || 'download';
			a.style.display = 'none';
			document.body.appendChild(a);
			a.click();
			document.body.removeChild(a);
			window.URL.revokeObjectURL(url);
			
			showNotification('success', `Successfully downloaded ${file.name}`);
		} catch (error) {
			console.error('FileManager: Download failed:', error);
			showNotification('error', `Failed to download ${file.name}: ${error instanceof Error ? error.message : 'Unknown error'}`);
		} finally {
			downloadingFiles.delete(file.id);
			downloadingFiles = downloadingFiles; // Trigger reactivity
		}
	}

	async function handleDelete(file: FileItem) {
		if (!confirm(`Are you sure you want to delete ${file.name}?`)) {
			return;
		}
		try {
			showNotification('info', `Deleting ${file.name}...`);
			await apiClient.deleteFile(file.id);
			showNotification('success', `Successfully deleted ${file.name}`);
			await refreshFileList();
		} catch (error) {
			console.error('Delete failed:', error);
			showNotification('error', `Failed to delete ${file.name}: ${error instanceof Error ? error.message : 'Unknown error'}`);
		}
	}

	async function refreshFileList() {
		if (refreshing) return;
		
		try {
			refreshing = true;
			console.log('FileManager: Starting file list refresh...');
			if (folderBrowser) {
				await folderBrowser.forceRefresh();
				console.log('FileManager: FolderBrowser force refresh completed');
			} else {
				console.warn('FileManager: FolderBrowser reference not available');
			}
			await loadStorageStats();
			console.log('FileManager: Storage stats refresh completed');
		} catch (error) {
			console.error('FileManager: Failed to refresh file list:', error);
			showNotification('error', 'Failed to refresh file list');
		} finally {
			refreshing = false;
		}
	}

	async function handleUploadSuccess(event: CustomEvent) {
		const { success, message } = event.detail;
		showNotification(success ? 'success' : 'error', message);
		
		if (success) {
			console.log('FileManager: Upload successful, starting immediate refresh...');
			
			try {
				// Force refresh immediately without delay
				if (folderBrowser) {
					await folderBrowser.forceRefresh();
					console.log('FileManager: File list refreshed successfully');
				}
				
				// Update storage stats
				await loadStorageStats();
				console.log('FileManager: Storage stats updated');
				
				showNotification('success', '✅ File list updated!');
			} catch (error) {
				console.error('FileManager: Error during refresh:', error);
				showNotification('error', 'Failed to refresh file list');
			}
		}
	}

    async function handlePreviewDownload(event: CustomEvent) {
        if (previewFile) {
            await handleDownload(previewFile);
        }
    }

	function showNotification(
		type: 'success' | 'error' | 'info' | 'warning',
		message: string
	) {
		const id = Date.now().toString();
		notifications = [...notifications, { id, type, message }];
		setTimeout(() => {
			notifications = notifications.filter((n) => n.id !== id);
		}, 5000);
	}
</script>

<main class="min-h-screen bg-gray-50 p-2 sm:p-4">
    {#if storageStats}
    <!-- Modern Dashboard Stats -->
    <div class="mt-6 bg-gradient-to-br from-white via-blue-50/50 to-indigo-50/30 border border-gray-200/60 rounded-2xl p-6 shadow-lg backdrop-blur-sm mb-6">
      <div class="flex flex-col lg:flex-row items-start lg:items-center justify-between space-y-4 lg:space-y-0">
        
        <!-- Stats Grid -->
        <div class="grid grid-cols-1 sm:grid-cols-2 gap-4 w-full lg:w-auto">
          
          <!-- Files Analytics Card -->
          <div class="group relative overflow-hidden bg-gradient-to-br from-emerald-500 to-green-600 rounded-xl p-4 text-white shadow-lg hover:shadow-xl transition-all duration-300 hover:-translate-y-1">
            <div class="absolute top-0 right-0 w-20 h-20 bg-white/10 rounded-full -translate-y-10 translate-x-10"></div>
            <div class="relative">
              <div class="flex items-center justify-between mb-2">
                <div class="flex items-center justify-center w-10 h-10 bg-white/20 rounded-lg backdrop-blur-sm">
                  <svg class="w-5 h-5 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z"></path>
                  </svg>
                </div>
                <div class="text-right">
                  <p class="text-2xl font-bold tracking-tight">{storageStats.file_count}</p>
                  <p class="text-green-100 text-xs font-medium uppercase tracking-wide">Total Files</p>
                </div>
              </div>
              <div class="flex items-center gap-1 text-green-100 text-xs">
                <svg class="w-3 h-3" fill="currentColor" viewBox="0 0 20 20">
                  <path fill-rule="evenodd" d="M12 7a1 1 0 110-2h5a1 1 0 011 1v5a1 1 0 11-2 0V8.414l-4.293 4.293a1 1 0 01-1.414 0L8 10.414l-4.293 4.293a1 1 0 01-1.414-1.414l5-5a1 1 0 011.414 0L11 10.586 14.586 7H12z" clip-rule="evenodd"></path>
                </svg>
                <span>Global Content</span>
              </div>
            </div>
          </div>

          <!-- Storage Analytics Card -->
          <div class="group relative overflow-hidden bg-gradient-to-br from-blue-500 to-indigo-600 rounded-xl p-4 text-white shadow-lg hover:shadow-xl transition-all duration-300 hover:-translate-y-1">
            <div class="absolute top-0 right-0 w-20 h-20 bg-white/10 rounded-full -translate-y-10 translate-x-10"></div>
            <div class="relative">
              <div class="flex items-center justify-between mb-2">
                <div class="flex items-center justify-center w-10 h-10 bg-white/20 rounded-lg backdrop-blur-sm">
                  <svg class="w-5 h-5 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 7v10c0 2.21 3.582 4 8 4s8-1.79 8-4V7M4 7c0 2.21 3.582 4 8 4s8-1.79 8-4M4 7c0-2.21 3.582-4 8-4s8 1.79 8 4m0 5c0 2.21-3.582 4-8 4s-8-1.79-8-4"></path>
                  </svg>
                </div>
                <div class="text-right">
                  <p class="text-2xl font-bold tracking-tight">{storageStats.total_size_mb} MB</p>
                  <p class="text-blue-100 text-xs font-medium uppercase tracking-wide">Storage Used</p>
                </div>
              </div>
              <div class="flex items-center gap-1 text-blue-100 text-xs">
                <svg class="w-3 h-3" fill="currentColor" viewBox="0 0 20 20">
                  <path fill-rule="evenodd" d="M3 4a1 1 0 011-1h12a1 1 0 110 2H4a1 1 0 01-1-1zm0 4a1 1 0 011-1h12a1 1 0 110 2H4a1 1 0 01-1-1zm0 4a1 1 0 011-1h12a1 1 0 110 2H4a1 1 0 01-1-1zm0 4a1 1 0 011-1h12a1 1 0 110 2H4a1 1 0 01-1-1z" clip-rule="evenodd"></path>
                </svg>
                <span>Total Capacity</span>
              </div>
            </div>
          </div>
        </div>

        <!-- Action Controls -->
        <div class="flex items-center gap-3 w-full lg:w-auto justify-center lg:justify-end">
          <div class="flex items-center gap-2 px-3 py-2 bg-white/60 backdrop-blur-sm rounded-xl border border-gray-200/60">
            <div class="w-2 h-2 bg-green-400 rounded-full animate-pulse"></div>
            <span class="text-xs font-medium text-gray-600">Cloud Storage Active</span>
          </div>
        </div>
      </div>
    </div>
    {/if}

	<div class="space-y-4 sm:space-y-6">
		<section class="bg-white shadow-sm rounded-lg border p-3 sm:p-4 lg:p-6">
			<FileUpload
				{currentPath}
				on:uploadComplete={handleUploadSuccess}
				on:notification={(e) => showNotification(e.detail.type, e.detail.message)}
			/>
		</section>

		<section class="bg-white shadow-sm rounded-lg border">
			<FolderBrowser
				bind:this={folderBrowser}
				{downloadingFiles}
				{refreshing}
				on:pathChanged={handlePathChanged}
				on:fileAction={handleFileAction}
				on:fileDeleted={handleFileDeleted}
				on:notification={(e) => showNotification(e.detail.type, e.detail.message)}
			/>
		</section>
	</div>
</main>

<FilePreview
	bind:file={previewFile}
	bind:show={showPreview}
	on:close={() => {
		showPreview = false;
		previewFile = null;
	}}
    on:download={handlePreviewDownload}
/>

{#each notifications as notification (notification.id)}
	<Notification
		type={notification.type}
		message={notification.message}
		on:dismiss={() => {
			notifications = notifications.filter((n) => n.id !== notification.id);
		}}
	/>
{/each}
