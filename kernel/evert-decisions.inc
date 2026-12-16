/* SPDX-License-Identifier: GPL-2.0-only */
/*
 * Modified for Evert on 16 December 2026. Table lookup and single-sample
 * estimates only. The original drivers use additional state and safeguards.
 * Downstream sources and credits are documented in LICENSING.md.
 */
/*
 * drivers/cpufreq/cpufreq_interactive.c
 *
 * Copyright (C) 2010 Google, Inc.
 *
 * This software is licensed under the terms of the GNU General Public
 * License version 2, as published by the Free Software Foundation, and
 * may be copied, distributed, and modified under those terms.
 *
 * This program is distributed in the hope that it will be useful,
 * but WITHOUT ANY WARRANTY; without even the implied warranty of
 * MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
 * GNU General Public License for more details.
 *
 *
 */
#include <linux/cpufreq.h>
struct cpufreq_interactive_tunables {unsigned int target_loads[3]; int ntarget_loads;};
struct cpufreq_interactive_policyinfo {
 struct cpufreq_policy *policy;
 struct cpufreq_frequency_table *freq_table;
};
/* Only a validated ascending table and no boost/efficiency flags. */
static int ev_match_index(struct cpufreq_policy *p, unsigned int target,
                       unsigned int relation, unsigned int *idx)
{
 int i;
 if (relation==CPUFREQ_RELATION_L)
    i=cpufreq_table_find_index_l(p,target,false);
 else if (relation==CPUFREQ_RELATION_H)
    i=cpufreq_table_find_index_h(p,target,false);
 else
    return -EINVAL;
 if(i<0)return i;
 *idx=i;
 return 0;
}
static unsigned int ev_freq_to_targetload(
	struct cpufreq_interactive_tunables *tunables, unsigned int freq)
{
	int i;
	unsigned int ret;




	for (i = 0; i < tunables->ntarget_loads - 1 &&
		    freq >= tunables->target_loads[i+1]; i += 2)
		;

	ret = tunables->target_loads[i];

	return ret;
}
static unsigned int ev_choose_freq(struct cpufreq_interactive_policyinfo *pcpu,
		unsigned int loadadjfreq)
{
	unsigned int freq = pcpu->policy->cur;
	unsigned int prevfreq, freqmin, freqmax;
	unsigned int tl;
	unsigned int index;

	freqmin = 0;
	freqmax = UINT_MAX;

	do {
		prevfreq = freq;
		tl = ev_freq_to_targetload(pcpu->policy->governor_data, freq);

		/*
		 * Find the lowest frequency where the computed load is less
		 * than or equal to the target load.
		 */

		if (ev_match_index(
			    pcpu->policy, loadadjfreq / tl,
			    CPUFREQ_RELATION_L, &index))
			break;
		freq = pcpu->freq_table[index].frequency;

		if (freq > prevfreq) {
			/* The previous frequency is too low. */
			freqmin = prevfreq;

			if (freq >= freqmax) {
				/*
				 * Find the highest frequency that is less
				 * than freqmax.
				 */
				if (ev_match_index(
					    pcpu->policy,
					    freqmax - 1, CPUFREQ_RELATION_H,
					    &index))
					break;
				freq = pcpu->freq_table[index].frequency;

				if (freq == freqmin) {
					/*
					 * The first frequency below freqmax
					 * has already been found to be too
					 * low.  freqmax is the lowest speed
					 * we found that is fast enough.
					 */
					freq = freqmax;
					break;
				}
			}
		} else if (freq < prevfreq) {
			/* The previous frequency is high enough. */
			freqmax = prevfreq;

			if (freq <= freqmin) {
				/*
				 * Find the lowest frequency that is higher
				 * than freqmin.
				 */
				if (ev_match_index(
					    pcpu->policy,
					    freqmin + 1, CPUFREQ_RELATION_L,
					    &index))
					break;
				freq = pcpu->freq_table[index].frequency;

				/*
				 * If freqmax is the first frequency above
				 * freqmin then we have already found that
				 * this speed is fast enough.
				 */
				if (freq == freqmax)
					break;
			}
		}

		/* If same frequency chosen as previous then done. */
	} while (freq != prevfreq);

	return freq;
}

/* Table lookup only. No clock changes. */
static int evert_index(const unsigned int *data,unsigned int n,unsigned int old_index,
                unsigned int load,unsigned int mode,unsigned int cap){
 struct cpufreq_frequency_table table[10]={0};
 struct cpufreq_policy policy={0};
 struct cpufreq_interactive_tunables t={{90,0,0},1};
 struct cpufreq_interactive_policyinfo view={&policy,table};
 unsigned int selected,idx=0;
 if(!data || (n!=7 && n!=9) || old_index>=n || load>100 || mode>1 || cap>=n)
    return -EINVAL;
 for(unsigned int i=0;i<n;i++){
   if(!data[i] || data[i]>2208000 || (i && data[i-1]>=data[i]))
      return -EINVAL;
   table[i].frequency=data[i];table[i].driver_data=i;
 }
 table[n].frequency=CPUFREQ_TABLE_END;
 if(mode) t=(struct cpufreq_interactive_tunables){{85,data[2],80},3};
 policy.governor_data=&t;
 policy.freq_table=table;
 policy.freq_table_sorted=CPUFREQ_TABLE_SORTED_ASCENDING;
 policy.min=data[0];policy.max=data[n-1];policy.cur=data[old_index];
 selected=ev_choose_freq(&view,policy.cur*load);
 policy.max=data[cap];
 if(ev_match_index(&policy,selected,CPUFREQ_RELATION_L,&idx) || idx>cap)return -EINVAL;
 return (int)idx;
}

/* Adapted from drivers/power/supply/qcom/smb-lib.c. */
/* Copyright (c) 2016-2018 The Linux Foundation. All rights reserved.
 *
 * This program is free software; you can redistribute it and/or modify
 * it under the terms of the GNU General Public License version 2 and
 * only version 2 as published by the Free Software Foundation.
 *
 * This program is distributed in the hope that it will be useful,
 * but WITHOUT ANY WARRANTY; without even the implied warranty of
 * MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
 * GNU General Public License for more details.
 */
#include <linux/power_supply.h>
#define smblib_dbg(...) ((void)0)
#define MIN_TEMP_C (-20)
#define HYSTERISIS_DEGC 2
#define MIN_MAX_TEMP_C 47
#define TAPER_COUNT 2
#define TAPER_DROP_MA 100
#define HYST_STEP_MV 50
enum {ZONE_FIRST=0,ZONE_HOT=10,ZONE_COLD=11,ZONE_NONE=255};
enum {CHARGING_LIMIT_RUN=1,EB_SRC=1};
enum mmi_chrg_step {
	STEP_MAX,
	STEP_NORM,
	STEP_EB,
	STEP_FULL,
	STEP_FLOAT,
	STEP_DEMO,
	STEP_STOP,
	STEP_NONE = 0xFF,
};
struct mmi_temp_zone {int temp_c,norm_mv,fcc_max_ma,fcc_norm_ma;};
struct mmi {struct mmi_temp_zone *temp_zones;
 int cl_ebchg,charger_rate,usbeb_present,vfloat_comp_mv,num_temp_zones,pres_temp_zone,max_chrg_temp,pres_chrg_step,chrg_taper_cnt,
 chrg_iterm,ebchg_state,inner_wls_used,wls_present,charging_limit_modes;};
struct smb_charger {struct mmi mmi; int fcc_votable,fv_votable,usb_icl_votable,chg_disable_votable;};
static int ev_get_effective_result(int v) {return v;}
static struct mmi_temp_zone ev_zones[5]={{0,4200,620,0},{10,4200,1550,620},{15,0,1550,1550},{45,4200,3000,2000},{60,4200,1550,0}};
static bool mmi_find_temp_zone(struct smb_charger *chip, int temp_c)
{
	int prev_zone, num_zones;
	struct mmi_temp_zone *ev_zones;
	int hotter_t, hotter_fcc;
	int colder_t, colder_fcc;
	int i;
	int max_temp;

	if (!chip) {
		smblib_dbg(chip, PR_MOTO, "called before chip valid!\n");
		return false;
	}

	ev_zones = chip->mmi.temp_zones;
	num_zones = chip->mmi.num_temp_zones;
	prev_zone = chip->mmi.pres_temp_zone;

	if (chip->mmi.max_chrg_temp >= MIN_MAX_TEMP_C)
		max_temp = chip->mmi.max_chrg_temp;
	else
		max_temp = ev_zones[num_zones - 1].temp_c;

	if (prev_zone == ZONE_NONE) {
		for (i = num_zones - 1; i >= 0; i--) {
			if (temp_c >= ev_zones[i].temp_c) {
				if (i == num_zones - 1)
					chip->mmi.pres_temp_zone = ZONE_HOT;
				else
					chip->mmi.pres_temp_zone = i + 1;
				return true;
			}
		}
		chip->mmi.pres_temp_zone = ZONE_COLD;
		return true;
	}

	if (prev_zone == ZONE_COLD) {
		if (temp_c >= MIN_TEMP_C + HYSTERISIS_DEGC)
			chip->mmi.pres_temp_zone = ZONE_FIRST;
	} else if (prev_zone == ZONE_HOT) {
		if (temp_c <=  max_temp - HYSTERISIS_DEGC)
			chip->mmi.pres_temp_zone = num_zones - 1;
	} else {
		if (prev_zone == ZONE_FIRST) {
			hotter_fcc = ev_zones[prev_zone + 1].fcc_max_ma;
			colder_fcc = 0;
			hotter_t = ev_zones[prev_zone].temp_c;
			colder_t = MIN_TEMP_C;
		} else if (prev_zone == num_zones - 1) {
			hotter_fcc = 0;
			colder_fcc = ev_zones[prev_zone - 1].fcc_max_ma;
			hotter_t = ev_zones[prev_zone].temp_c;
			colder_t = ev_zones[prev_zone - 1].temp_c;
		} else {
			hotter_fcc = ev_zones[prev_zone + 1].fcc_max_ma;
			colder_fcc = ev_zones[prev_zone - 1].fcc_max_ma;
			hotter_t = ev_zones[prev_zone].temp_c;
			colder_t = ev_zones[prev_zone - 1].temp_c;
		}

		if (ev_zones[prev_zone].fcc_max_ma < hotter_fcc)
			hotter_t += HYSTERISIS_DEGC;

		if (ev_zones[prev_zone].fcc_max_ma < colder_fcc)
			colder_t -= HYSTERISIS_DEGC;

		if (temp_c < MIN_TEMP_C)
			chip->mmi.pres_temp_zone = ZONE_COLD;
		else if (temp_c >= max_temp)
			chip->mmi.pres_temp_zone = ZONE_HOT;
		else if (temp_c >= hotter_t)
			chip->mmi.pres_temp_zone++;
		else if (temp_c < colder_t)
			chip->mmi.pres_temp_zone--;
	}

	if (prev_zone != chip->mmi.pres_temp_zone) {
		smblib_dbg(chip, PR_MOTO,
			   "Entered Temp Zone %d!\n",
			   chip->mmi.pres_temp_zone);
		return true;
	}

	return false;
}
static bool mmi_has_current_tapered(struct smb_charger *chip,
				    int batt_ma, int taper_ma)
{
	bool change_state = false;
	int allowed_fcc, target_ma;

	if (!chip) {
		smblib_dbg(chip, PR_MOTO, "called before chip valid!\n");
		return false;
	}

	allowed_fcc = ev_get_effective_result(chip->fcc_votable) / 1000;

	if (allowed_fcc >= taper_ma)
		target_ma = taper_ma;
	else
		target_ma = allowed_fcc - TAPER_DROP_MA;

	if (batt_ma < 0) {
		batt_ma *= -1;
		if (batt_ma <= target_ma)
			if (chip->mmi.chrg_taper_cnt >= TAPER_COUNT) {
				change_state = true;
				chip->mmi.chrg_taper_cnt = 0;
			} else
				chip->mmi.chrg_taper_cnt++;
		else
			chip->mmi.chrg_taper_cnt = 0;
	} else {
		if (chip->mmi.chrg_taper_cnt >= TAPER_COUNT) {
			change_state = true;
			chip->mmi.chrg_taper_cnt = 0;
		} else
			chip->mmi.chrg_taper_cnt++;
	}

	return change_state;
}
static struct smb_charger ev_setup(void){
 struct smb_charger c={0};
 c.mmi.temp_zones=ev_zones; c.mmi.num_temp_zones=5; c.mmi.pres_temp_zone=ZONE_NONE;
 c.mmi.chrg_iterm=155; c.mmi.pres_chrg_step=STEP_NONE;
 c.fcc_votable=ev_zones[3].fcc_max_ma*1000;
 return c;
}
/* Missing input is a simulation veto. A veto is not a hardware shutdown. */
static int ev_tick(struct smb_charger *chip,int charger_present,int batt_temp,
                int batt_soc,int batt_mv,int batt_ma,int valid){
 struct mmi *mmi=&chip->mmi;
 int max_fv_mv=4400;
 bool eb_chrg_allowed=false;
 if(valid!=15) return -1;
 mmi_find_temp_zone(chip,batt_temp);
 int zi=mmi->pres_temp_zone;
 struct mmi_temp_zone *zone=zi>=0 && zi<5?&ev_zones[zi]:NULL;
 if (!charger_present &&
	    (mmi->ebchg_state != EB_SRC) &&
	    !(mmi->inner_wls_used && mmi->wls_present)) {
		mmi->pres_chrg_step = STEP_NONE;
	} else if ((mmi->pres_temp_zone == ZONE_HOT) ||
		   (mmi->pres_temp_zone == ZONE_COLD) ||
		   (mmi->charging_limit_modes == CHARGING_LIMIT_RUN)) {
		chip->mmi.pres_chrg_step = STEP_STOP;
	} else if ((mmi->pres_chrg_step == STEP_NONE) ||
		   (mmi->pres_chrg_step == STEP_STOP)) {
		if (zone->norm_mv && (batt_mv >= zone->norm_mv)) {
			if (zone->fcc_norm_ma)
				mmi->pres_chrg_step = STEP_NORM;
			else
				mmi->pres_chrg_step = STEP_STOP;
		} else
			mmi->pres_chrg_step = STEP_MAX;
	} else if (mmi->pres_chrg_step == STEP_MAX) {
		if (!zone->norm_mv) {
			/* No Step in this Zone */
			mmi->chrg_taper_cnt = 0;
			if ((batt_mv + HYST_STEP_MV) >= max_fv_mv)
				mmi->pres_chrg_step = STEP_NORM;
			else
				mmi->pres_chrg_step = STEP_MAX;
		} else if ((batt_mv + HYST_STEP_MV) < zone->norm_mv) {
			mmi->chrg_taper_cnt = 0;
			mmi->pres_chrg_step = STEP_MAX;
		} else if (!zone->fcc_norm_ma)
			mmi->pres_chrg_step = STEP_FLOAT;
		else if (mmi_has_current_tapered(chip, batt_ma,
						 zone->fcc_norm_ma)) {
			mmi->chrg_taper_cnt = 0;

			mmi->pres_chrg_step = STEP_NORM;
		}
	} else if (mmi->pres_chrg_step == STEP_NORM) {
		if (!zone->fcc_norm_ma)
			mmi->pres_chrg_step = STEP_STOP;
		else if ((batt_soc < 100) ||
			 (batt_mv + HYST_STEP_MV) < max_fv_mv) {
			mmi->chrg_taper_cnt = 0;
			mmi->pres_chrg_step = STEP_NORM;
		} else if (mmi_has_current_tapered(chip, batt_ma,
						   mmi->chrg_iterm)) {
			if (eb_chrg_allowed)
				mmi->pres_chrg_step = STEP_EB;
			else
				mmi->pres_chrg_step = STEP_FULL;
		}
	} else if (mmi->pres_chrg_step == STEP_EB) {
		if ((batt_soc < 95) || !eb_chrg_allowed) {
			mmi->chrg_taper_cnt = 0;
			mmi->pres_chrg_step = STEP_NORM;
		}
	} else if (mmi->pres_chrg_step == STEP_FULL) {
		if (batt_soc <= 99) {
			mmi->chrg_taper_cnt = 0;
			mmi->pres_chrg_step = STEP_NORM;
		} else if (eb_chrg_allowed) {
			mmi->pres_chrg_step = STEP_EB;
		}
	} else if (mmi->pres_chrg_step == STEP_FLOAT) {
		if ((zone->fcc_norm_ma) ||
		    ((batt_mv + HYST_STEP_MV) < zone->norm_mv))
			mmi->pres_chrg_step = STEP_MAX;

	}


 return mmi->pres_chrg_step;
}

/* Each observation starts independently. Output is only a hypothetical step number. */
static int evert_classify(int decic,int soc,int uv,int ua,int present,int valid,int stale,int fault){
 union power_supply_propval temp={.intval=decic}, voltage={.intval=uv};
 union power_supply_propval amps={.intval=ua}, level={.intval=soc};
 struct smb_charger mock=ev_setup();
 if(valid!=15 || stale || fault || present!=1 || soc<0 || soc>100 ||
    decic < -250 || decic>650 || uv<2500000 || uv>4400000 || ua < -5000000 || ua > 5000000)
    return -EINVAL;
 /* Mainline current is charge-positive. Convert only after checking bounds. */
 return ev_tick(&mock,1,temp.intval/10,level.intval,voltage.intval/1000,
             -amps.intval/1000,valid);
}
#undef smblib_dbg
