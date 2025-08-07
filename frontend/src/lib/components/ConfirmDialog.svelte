<script lang="ts">
  import { createEventDispatcher } from 'svelte';
  import LoadingSpinner from './LoadingSpinner.svelte';

  export let show = true;
  export let title: string;
  export let message: string;
  export let confirmText = 'Confirm';
  export let cancelText = 'Cancel';
  export let type: 'default' | 'danger' = 'default';
  export let loading = false;

  const dispatch = createEventDispatcher();

  function handleConfirm() {
    if (!loading) {
      dispatch('confirm');
    }
  }

  function handleCancel() {
    if (!loading) {
      dispatch('cancel');
    }
  }

  function handleKeydown(event: KeyboardEvent) {
    if (event.key === 'Escape' && !loading) {
      handleCancel();
    }
  }
</script>

<svelte:window on:keydown={handleKeydown} />

{#if show}
  <div class="fixed inset-0 bg-black/60 backdrop-blur-sm flex items-center justify-center z-50 p-4">
    <div class="bg-white/95 backdrop-blur-sm rounded-2xl shadow-2xl max-w-md w-full border border-gray-200/50">
      <div class="p-6">
        <!-- Header with Icon -->
        <div class="flex items-center gap-3 mb-4">
          <div class="flex items-center justify-center w-12 h-12 rounded-xl {type === 'danger' ? 'bg-red-100' : 'bg-blue-100'}">
            {#if type === 'danger'}
              <svg class="w-6 h-6 text-red-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-2.5L13.732 4c-.77-.833-1.732-.833-2.464 0L4.35 16.5c-.77.833.192 2.5 1.732 2.5z"></path>
              </svg>
            {:else}
              <svg class="w-6 h-6 text-blue-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M8.228 9c.549-1.165 2.03-2 3.772-2 2.21 0 4 1.343 4 3 0 1.4-1.278 2.575-3.006 2.907-.542.104-.994.54-.994 1.093m0 3h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z"></path>
              </svg>
            {/if}
          </div>
          <div>
            <h3 class="text-xl font-bold text-gray-900">
              {title}
            </h3>
          </div>
        </div>
        
        <p class="text-gray-600 mb-6 leading-relaxed">
          {message}
        </p>
        
        <div class="flex flex-col sm:flex-row justify-end gap-3">
          <button
            type="button"
            on:click={handleCancel}
            disabled={loading}
            class="inline-flex items-center justify-center gap-1.5 px-4 py-2.5 text-sm font-medium text-gray-700 bg-white border border-gray-300 rounded-lg hover:bg-gray-50 hover:border-gray-400 transition-all duration-200 hover:shadow-sm disabled:opacity-50 disabled:cursor-not-allowed w-full sm:w-auto"
          >
            <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12"></path>
            </svg>
            {cancelText}
          </button>
          <button
            type="button"
            on:click={handleConfirm}
            disabled={loading}
            class="inline-flex items-center justify-center gap-1.5 px-4 py-2.5 text-sm font-medium text-white rounded-lg transition-all duration-200 hover:shadow-lg hover:-translate-y-0.5 disabled:opacity-50 disabled:cursor-not-allowed disabled:hover:translate-y-0 disabled:hover:shadow-none w-full sm:w-auto"
            class:bg-gradient-to-r={true}
            class:from-red-600={type === 'danger'}
            class:to-red-500={type === 'danger'}
            class:border-red-600={type === 'danger'}
            class:hover:from-red-700={type === 'danger' && !loading}
            class:hover:to-red-600={type === 'danger' && !loading}
            class:hover:border-red-700={type === 'danger' && !loading}
            class:from-blue-600={type === 'default'}
            class:to-blue-500={type === 'default'}
            class:border-blue-600={type === 'default'}
            class:hover:from-blue-700={type === 'default' && !loading}
            class:hover:to-blue-600={type === 'default' && !loading}
            class:hover:border-blue-700={type === 'default' && !loading}
            style="border-width: 1px;"
          >
            {#if loading}
              <div class="w-4 h-4 border-2 border-white border-t-transparent rounded-full animate-spin"></div>
            {:else if type === 'danger'}
              <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16"></path>
              </svg>
            {:else}
              <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M5 13l4 4L19 7"></path>
              </svg>
            {/if}
            <span>{confirmText}</span>
          </button>
        </div>
      </div>
    </div>
  </div>
{/if}
