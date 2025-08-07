<script lang="ts">
  import { createEventDispatcher } from 'svelte';

  export let show = false;

  const dispatch = createEventDispatcher();

  let searchTerm = '';
  let fileType = '';
  let minSize = '';
  let maxSize = '';
  let fromDate = '';
  let toDate = '';

  function performSearch() {
    const searchParams = {
      term: searchTerm,
      fileType,
      minSize: minSize ? parseInt(minSize) : undefined,
      maxSize: maxSize ? parseInt(maxSize) : undefined,
      fromDate,
      toDate
    };

    dispatch('search', searchParams);
    closeDialog();
  }

  function closeDialog() {
    show = false;
    dispatch('close');
  }

  function resetForm() {
    searchTerm = '';
    fileType = '';
    minSize = '';
    maxSize = '';
    fromDate = '';
    toDate = '';
  }
</script>

{#if show}
  <div class="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50">
    <div class="bg-white rounded-lg shadow-xl max-w-md w-full mx-4 p-6">
      <h3 class="text-lg font-semibold text-gray-900 mb-4">Advanced Search</h3>
      
      <form on:submit|preventDefault={performSearch} class="space-y-4">
        <div>
          <label for="searchTerm" class="block text-sm font-medium text-gray-700">Search Term</label>
          <input
            id="searchTerm"
            type="text"
            bind:value={searchTerm}
            placeholder="File name or content..."
            class="mt-1 block w-full rounded-md border-gray-300 shadow-sm focus:border-blue-500 focus:ring-blue-500"
          />
        </div>

        <div>
          <label for="fileType" class="block text-sm font-medium text-gray-700">File Type</label>
          <select
            id="fileType"
            bind:value={fileType}
            class="mt-1 block w-full rounded-md border-gray-300 shadow-sm focus:border-blue-500 focus:ring-blue-500"
          >
            <option value="">All types</option>
            <option value="image">Images</option>
            <option value="document">Documents</option>
            <option value="text">Text files</option>
            <option value="video">Videos</option>
            <option value="audio">Audio</option>
          </select>
        </div>

        <div class="grid grid-cols-2 gap-4">
          <div>
            <label for="minSize" class="block text-sm font-medium text-gray-700">Min Size (MB)</label>
            <input
              id="minSize"
              type="number"
              bind:value={minSize}
              min="0"
              placeholder="0"
              class="mt-1 block w-full rounded-md border-gray-300 shadow-sm focus:border-blue-500 focus:ring-blue-500"
            />
          </div>
          <div>
            <label for="maxSize" class="block text-sm font-medium text-gray-700">Max Size (MB)</label>
            <input
              id="maxSize"
              type="number"
              bind:value={maxSize}
              min="0"
              placeholder="100"
              class="mt-1 block w-full rounded-md border-gray-300 shadow-sm focus:border-blue-500 focus:ring-blue-500"
            />
          </div>
        </div>

        <div class="grid grid-cols-2 gap-4">
          <div>
            <label for="fromDate" class="block text-sm font-medium text-gray-700">From Date</label>
            <input
              id="fromDate"
              type="date"
              bind:value={fromDate}
              class="mt-1 block w-full rounded-md border-gray-300 shadow-sm focus:border-blue-500 focus:ring-blue-500"
            />
          </div>
          <div>
            <label for="toDate" class="block text-sm font-medium text-gray-700">To Date</label>
            <input
              id="toDate"
              type="date"
              bind:value={toDate}
              class="mt-1 block w-full rounded-md border-gray-300 shadow-sm focus:border-blue-500 focus:ring-blue-500"
            />
          </div>
        </div>

        <div class="flex justify-end space-x-3 pt-4">
          <button
            type="button"
            on:click={resetForm}
            class="px-4 py-2 text-gray-700 bg-gray-100 hover:bg-gray-200 rounded-md"
          >
            Reset
          </button>
          <button
            type="button"
            on:click={closeDialog}
            class="px-4 py-2 text-gray-700 bg-gray-100 hover:bg-gray-200 rounded-md"
          >
            Cancel
          </button>
          <button
            type="submit"
            class="px-4 py-2 bg-blue-600 text-white hover:bg-blue-700 rounded-md"
          >
            Search
          </button>
        </div>
      </form>
    </div>
  </div>
{/if}
