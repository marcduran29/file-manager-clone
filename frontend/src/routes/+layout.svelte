<script lang="ts">
	import '../app.css';
</script>

<!-- Minimal layout that doesn't force any UI elements -->
<slot />

<style>
	:global(body) {
		margin: 0;
		font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', 'Roboto', 'Oxygen',
			'Ubuntu', 'Cantarell', 'Open Sans', 'Helvetica Neue', sans-serif;
	}
</style>
