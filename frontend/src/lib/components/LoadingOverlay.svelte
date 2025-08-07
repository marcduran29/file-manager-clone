<script lang="ts">
  import LoadingSpinner from './LoadingSpinner.svelte';

  export let show = false;
  export let message = 'Loading...';
</script>

{#if show}
  <div class="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50">
    <div class="bg-white rounded-lg p-6 shadow-xl">
      <div class="flex items-center space-x-4">
        <LoadingSpinner />
        <span class="text-gray-700">{message}</span>
      </div>
    </div>
  </div>
{/if}
