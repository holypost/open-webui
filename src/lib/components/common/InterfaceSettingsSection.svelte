<script lang="ts">
	import { getContext } from 'svelte';
	import ModelSettingsSection from '$lib/components/workspace/Models/ModelSettingsSection.svelte';

	const i18n: any = getContext('i18n');

	export let title = '';
	export let headingClass = '';
	// Embedded in the admin defaults, each section collapses like a model editor row.
	export let collapsible = false;
	export let configured = 0;
</script>

{#if collapsible}
	<ModelSettingsSection
		label={title}
		summary={configured ? `${configured} ${$i18n.t('settings configured')}` : ''}
	>
		<div
			class="flex flex-col divide-y divide-base-200/80 dark:divide-base-800/80 [&>div]:-mx-2 [&>div]:rounded-lg [&>div]:px-2 [&>div]:py-2.5 [&>div]:transition-colors [&>div]:hover:bg-base-1000/[0.04] [&>div]:focus-within:bg-base-1000/[0.04] dark:[&>div]:hover:bg-base-0/[0.06] dark:[&>div]:focus-within:bg-base-0/[0.06]"
		>
			<slot />
		</div>
	</ModelSettingsSection>
{:else}
	<div>
		<h3 class={headingClass}>{title}</h3>
		<div
			class="flex flex-col divide-y divide-base-200/80 dark:divide-base-800/80 [&>div]:-mx-2 [&>div]:rounded-lg [&>div]:px-2 [&>div]:py-2.5 [&>div]:transition-colors [&>div]:hover:bg-base-1000/[0.04] [&>div]:focus-within:bg-base-1000/[0.04] dark:[&>div]:hover:bg-base-0/[0.06] dark:[&>div]:focus-within:bg-base-0/[0.06]"
		>
			<slot />
		</div>
	</div>
{/if}
