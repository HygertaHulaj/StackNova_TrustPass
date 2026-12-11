import { computed, ref, watch, type Ref } from 'vue'

/** Client-side paging for lists the API returns whole (passports, certificates, QR labels). */
export function usePaged<T>(rows: Ref<T[]>, initialSize = 10) {
  const page = ref(1)
  const pageSize = ref(initialSize)
  const pageRows = computed(() => rows.value.slice((page.value - 1) * pageSize.value, page.value * pageSize.value))
  // A filter or a smaller list must never leave the user on an empty page
  watch(
    () => rows.value.length,
    (n) => {
      const last = Math.max(1, Math.ceil(n / pageSize.value))
      if (page.value > last) page.value = last
    },
  )
  return { page, pageSize, pageRows }
}
