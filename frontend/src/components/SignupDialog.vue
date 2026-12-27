<script setup lang="ts">
import { onMounted, reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import { errorText } from '@/api/request'
import type { Activity } from '@/api/types'
import { courseImage, dateText, roleName } from '@/utils/format'
import { useSignupStore } from '@/stores/signup'

const props = defineProps<{ activity: Activity }>()
const emit = defineEmits(['close'])
const router = useRouter()
const signup = useSignupStore()
const dialog = ref<HTMLDialogElement>()
const form = reactive({ roleId: 0, name: '', wechat: '', identity: '', school: '' })
const error = ref('')
const saving = ref(false)

onMounted(() => dialog.value?.showModal())

async function submit() {
  error.value = ''
  saving.value = true
  try {
    await signup.submit(props.activity.id, form)
    dialog.value?.close()
    router.push({ name: 'my-signups' })
  } catch (reason) {
    error.value = errorText(reason)
  } finally {
    saving.value = false
  }
}
</script>

<template>
  <dialog ref="dialog" aria-labelledby="form-title" @close="emit('close')">
    <form @submit.prevent="submit">
      <div class="actions">
        <h2 id="form-title">助教报名</h2>
        <button type="button" class="close" aria-label="关闭" @click="dialog?.close()">×</button>
      </div>
      <div class="course">
        <img :src="courseImage(activity.id)" alt="">
        <div>
          <h3>{{ activity.title }}</h3>
          <p class="info">{{ dateText(activity.startAt) }} – {{ dateText(activity.endAt) }}</p>
        </div>
      </div>
      <fieldset class="role-options">
        <legend>报名岗位</legend>
        <label v-for="role in activity.roles" :key="role.id">
          <input v-model="form.roleId" type="radio" name="role" :value="role.id" required>
          {{ roleName(role.type) }}
          <small>{{ role.remaining ? '剩 ' + role.remaining + ' 名' : '已满，可待审' }}</small>
        </label>
      </fieldset>
      <label>姓名
        <input v-model.trim="form.name" type="text" placeholder="请输入姓名" maxlength="20" required>
      </label>
      <label>微信号
        <input v-model.trim="form.wechat" type="text" placeholder="请输入微信号" maxlength="50" required>
      </label>
      <fieldset>
        <legend>当前身份</legend>
        <label><input v-model="form.identity" type="radio" name="identity" value="student" required> 学生</label>
        <label><input v-model="form.identity" type="radio" name="identity" value="employed"> 在职</label>
      </fieldset>
      <label>学校
        <input v-model.trim="form.school" type="text" placeholder="请输入学校名称" maxlength="50" required>
      </label>
      <p v-if="error" class="notice" role="alert">{{ error }}</p>
      <div class="form-buttons">
        <button type="button" class="secondary" @click="dialog?.close()">取消</button>
        <button class="primary" :disabled="saving">{{ saving ? '提交中…' : '提交报名' }}</button>
      </div>
    </form>
  </dialog>
</template>

<style scoped>
form {
  display: grid;
  gap: 18px;
  padding: 28px;
}

form h2 {
  margin: 0;
}

form .course {
  padding: 14px;
  background: #f4f7fc;
  border-radius: 12px;
}

form .course img {
  width: 46px;
}

form h3 {
  font-size: 17px;
}

form .course p {
  margin-top: 3px;
}

input[type="text"] {
  display: block;
  width: 100%;
  margin-top: 7px;
  padding: 10px 12px;
  border-radius: 8px;
  border: 1px solid #d5deeb;
}

fieldset {
  padding: 0;
  border: none;
}

legend {
  margin-bottom: 8px;
  padding: 0;
}

fieldset label {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  margin-right: 18px;
  cursor: pointer;
}

input[type="radio"] {
  margin: 0;
  width: 16px;
  height: 16px;
  accent-color: #2664ed;
}

@media (max-width: 680px) {
  form {
    padding: 17px;
    gap: 14px;
  }

  .role-options label {
    display: flex;
    margin-top: 5px;
  }
}
</style>
