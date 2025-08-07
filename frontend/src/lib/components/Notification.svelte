<script lang="ts">
  import { onMount } from 'svelte';

  export let type: 'success' | 'error' | 'info' | 'warning' = 'info';
  export let message: string;
  export let duration = 5000;
  export let dismissible = true;

  let visible = true;
  let timeoutId: ReturnType<typeof setTimeout>;

  onMount(() => {
    if (duration > 0) {
      timeoutId = setTimeout(() => {
        visible = false;
      }, duration);
    }

    return () => {
      if (timeoutId) {
        clearTimeout(timeoutId);
      }
    };
  });

  function dismiss() {
    visible = false;
  }

  $: iconMap = {
    success: '✅',
    error: '❌',
    info: 'ℹ️',
    warning: '⚠️'
  };

  $: colorClasses = {
    success: 'bg-green-50 border-green-200 text-green-800',
    error: 'bg-red-50 border-red-200 text-red-800',
    info: 'bg-blue-50 border-blue-200 text-blue-800',
    warning: 'bg-yellow-50 border-yellow-200 text-yellow-800'
  };
</script>

{#if visible}
  <div
    class="fixed top-4 right-4 max-w-sm w-full z-50 transform transition-all duration-300 ease-in-out"
    class:translate-x-0={visible}
    class:translate-x-full={!visible}
  >
    <div class="rounded-lg border p-4 shadow-lg {colorClasses[type]}">
      <div class="flex items-start">
        <div class="flex-shrink-0">
          <span class="text-lg">{iconMap[type]}</span>
        </div>
        <div class="ml-3 flex-1">
          <p class="text-sm font-medium">
            {message}
          </p>
        </div>
        {#if dismissible}
          <div class="ml-auto pl-3">
            <button
              type="button"
              class="inline-flex rounded-md p-1.5 hover:bg-black hover:bg-opacity-10 focus:outline-none focus:ring-2 focus:ring-offset-2 transition-colors"
              on:click={dismiss}
            >
              <span class="sr-only">Dismiss</span>
              <span class="text-lg">✕</span>
            </button>
          </div>
        {/if}
      </div>
    </div>
  </div>
{/if}
