{{- define "siftlock.name" -}}
siftlock
{{- end -}}

{{- define "siftlock.fullname" -}}
{{ include "siftlock.name" . }}
{{- end -}}
