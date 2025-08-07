<script lang="ts">
  import { createEventDispatcher } from 'svelte';
  import type { FileItem } from '../types';
  import { formatFileSize, formatDate } from '../utils';

  export let files: FileItem[] = [];
  export let loading = false;

  const dispatch = createEventDispatcher();

  function handleFileAction(action: string, file: FileItem) {
    dispatch('fileAction', { action, file });
  }
</script>

<div class="file-list">
  {#if loading}
    <div class="flex justify-center items-center py-8">
      <div class="text-gray-500">Loading files...</div>
    </div>
  {:else if files.length === 0}
    <div class="text-center py-8 text-gray-500">
      <span class="text-4xl">📁</span>
      <p class="mt-2">No files found</p>
    </div>
  {:else}
    <div class="space-y-2">
      {#each files as file}
        <div class="flex flex-col sm:flex-row items-start sm:items-center justify-between p-3 bg-white border border-gray-200 rounded hover:bg-gray-50 space-y-2 sm:space-y-0">
          <div class="flex items-start sm:items-center space-x-3 w-full sm:w-auto min-w-0">
            <span class="text-gray-600 text-xl mt-1 sm:mt-0">📄</span>
            <div class="min-w-0 flex-1">
              <button
                on:click={() => handleFileAction('preview', file)}
                class="text-gray-800 hover:text-blue-600 font-medium text-left break-all"
              >
                {file.name || file.filename}
              </button>
              <p class="text-sm text-gray-500 break-all">
                {formatFileSize(file.size || 0)} • {file.content_type || 'Unknown'} • {formatDate(file.upload_date || file.created_date || '')}
              </p>
            </div>
          </div>
          
          <div class="flex flex-wrap gap-1 sm:gap-2 w-full sm:w-auto justify-start sm:justify-end">
            <button
              on:click={() => handleFileAction('preview', file)}
              class="text-blue-600 hover:text-blue-800 text-sm px-2 py-1 rounded hover:bg-blue-50"
            >
              👁️ Preview
            </button>
            <button
              on:click={() => handleFileAction('download', file)}
              class="text-green-600 hover:text-green-800 text-sm px-2 py-1 rounded hover:bg-green-50"
            >
              💾 Download
            </button>
            <button
              on:click={() => handleFileAction('delete', file)}
              class="text-red-600 hover:text-red-800 text-sm px-2 py-1 rounded hover:bg-red-50"
            >
              🗑️ Delete
            </button>
          </div>
        </div>
      {/each}
    </div>
  {/if}
</div>
