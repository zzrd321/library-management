/** Element Plus 标签/按钮的语义色类型（业务代码统一引用，避免各页面写字符串）。 */
export type TagType = 'primary' | 'success' | 'info' | 'warning' | 'danger'

export const TAG_TYPES: readonly TagType[] = ['primary', 'success', 'info', 'warning', 'danger']

export type ButtonType = 'primary' | 'success' | 'warning' | 'danger' | 'info' | 'default'

export type FormFieldType =
  | 'input'
  | 'textarea'
  | 'number'
  | 'select'
  | 'switch'
  | 'date'
  | 'datetime'

export type QueryFieldType = 'input' | 'select' | 'date' | 'daterange' | 'number'
